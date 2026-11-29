from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from time import monotonic, sleep
from urllib.parse import quote

import httpx


API_URL = "https://api.parallel.ai"
SEARCH_RATES = {"fast": 1, "advanced": 5}
RESEARCH_RATES = {"low": 10, "medium": 50, "high": 250}
TASK_RATES = {"pro": 100, "ultra": 300}


class ParallelError(RuntimeError):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


def _usd(value: object) -> Decimal | None:
    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        return None
    return amount if amount.is_finite() and amount >= 0 else None


@dataclass
class ParallelCosts:
    entries: list[tuple[str, Decimal, bool]] = field(default_factory=list)

    def record(
        self, tool: str, response: dict, rate: int, sku: str, default_count: int = 1
    ) -> None:
        meta = response.get("_meta")
        usage = meta.get("parallel/usage") if isinstance(meta, dict) else None
        for candidate in (usage, response.get("usage")):
            if isinstance(candidate, dict):
                exact = _usd(candidate.get("cost_usd"))
                if exact is not None:
                    self.entries.append((tool, exact, False))
                    return
        # REST Search and Extract return SKU counts, not dollars.
        counts = response.get("usage")
        if isinstance(counts, list):
            billed = [
                item["count"]
                for item in counts
                if isinstance(item, dict) and item.get("name") == sku
                and type(item.get("count")) is int and item["count"] >= 0
            ]
            if billed:
                default_count = sum(billed)
        self.entries.append((tool, Decimal(rate * default_count) / 1000, True))

    def summary(self) -> str:
        total = sum((amount for _, amount, _ in self.entries), Decimal(0))
        estimated = any(estimated for _, _, estimated in self.entries)
        qualifier = "list-price estimate" if estimated else "reported usage"
        if not self.entries:
            qualifier = "no completed calls recorded"
        return f"Parallel cost: US${total:f} ({qualifier}; {len(self.entries)} completed calls)"


class ParallelClient:
    def __init__(self, api_key: str, http: httpx.Client):
        self._key = api_key
        self._http = http
        self.costs = ParallelCosts()

    def _request(self, method: str, path: str, *, bearer=False, timeout=60, **kwargs) -> dict:
        headers = (
            {"Authorization": f"Bearer {self._key}"} if bearer else {"x-api-key": self._key}
        )
        try:
            response = self._http.request(
                method, API_URL + path, headers=headers, timeout=timeout, **kwargs
            )
            response.raise_for_status()
            data = response.json()
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            raise ParallelError(f"Parallel {method} returned HTTP {status}.", status) from None
        except httpx.RequestError:
            raise ParallelError("Could not reach Parallel or the request timed out.") from None
        except ValueError:
            raise ParallelError("Parallel returned invalid JSON.") from None
        if not isinstance(data, dict):
            raise ParallelError("Parallel returned an unexpected response.")
        return data

    def web_search(
        self, objective: str, search_queries: list[str], mode: str = "fast"
    ) -> dict:
        if not isinstance(search_queries, list) or not 1 <= len(search_queries) <= 5 or not all(
            isinstance(query, str) and query.strip() for query in search_queries
        ):
            raise ValueError("Provide one to five non-empty keyword queries.")
        if mode not in SEARCH_RATES:
            raise ValueError("Search mode must be fast or advanced.")
        data = self._request("POST", "/v1/search", json={
            "objective": objective, "search_queries": search_queries, "mode": mode,
        })
        self.costs.record("web_search", data, SEARCH_RATES[mode], "sku_search")
        return data

    def web_fetch(self, urls: list[str], objective: str, full_content: bool = False) -> dict:
        if not isinstance(urls, list) or not 1 <= len(urls) <= 5 or not all(
            isinstance(url, str) and url.startswith(("https://", "http://")) for url in urls
        ):
            raise ValueError("Provide one to five HTTP(S) URLs.")
        body = {"urls": urls, "objective": objective}
        if full_content:
            body["advanced_settings"] = {"full_content": True}
        data = self._request("POST", "/v1/extract", json=body)
        self.costs.record("web_fetch", data, 1, "sku_extract_excerpts", len(urls))
        return data

    def web_research(
        self, question: str, reasoning_effort: str = "medium", previous_response_id: str | None = None
    ) -> dict:
        if reasoning_effort not in RESEARCH_RATES:
            raise ValueError("Research effort must be low, medium, or high.")
        body = {"model": "parallel", "input": question, "reasoning": {"effort": reasoning_effort}}
        if previous_response_id:
            body["previous_response_id"] = previous_response_id
        data = self._request("POST", "/v1/responses", bearer=True, timeout=120, json=body)
        if data.get("status") != "completed":
            raise ParallelError("Parallel Responses did not complete.")
        rate = RESEARCH_RATES.get(data.get("effort_used"), RESEARCH_RATES[reasoning_effort])
        self.costs.record("web_research", data, rate, "")
        return data

    def deep_research(self, question: str, processor: str = "pro") -> dict:
        if processor not in TASK_RATES:
            raise ValueError("Task processor must be pro or ultra.")
        run = self._request("POST", "/v1/tasks/runs", json={
            "input": question, "processor": processor,
            "task_spec": {"output_schema": {"type": "text"}},
        })
        run_id = run.get("run_id")
        if not isinstance(run_id, str) or not run_id:
            raise ParallelError("Parallel Task API did not return a run ID.")
        if run.get("status") == "failed":
            raise ParallelError(f"Parallel Task {run_id} failed.")
        path = f"/v1/tasks/runs/{quote(run_id, safe='')}/result"
        deadline = monotonic() + 3600
        while monotonic() < deadline:
            try:
                data = self._request("GET", path, params={"timeout": 25}, timeout=35)
            except ParallelError as exc:
                if exc.status != 408:
                    raise ParallelError(f"Parallel Task {run_id}: {exc}", exc.status) from None
                sleep(1)
                continue
            if data.get("run", {}).get("status") != "completed":
                raise ParallelError(f"Parallel Task {run_id} did not complete.")
            self.costs.record("deep_research", data, TASK_RATES[processor], "")
            return data
        raise ParallelError(f"Parallel Task {run_id} is still pending after the polling limit.")
