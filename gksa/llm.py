from ipaddress import ip_address
from urllib.parse import urlsplit

import httpx


class LLMError(RuntimeError):
    pass


def _loopback(hostname: str | None) -> bool:
    if not hostname:
        return False
    if hostname.rstrip(".").lower() == "localhost":
        return True
    try:
        return ip_address(hostname).is_loopback
    except ValueError:
        return False


def _utf8_clean(value):
    if isinstance(value, str):
        return value.encode("utf-8", "replace").decode("utf-8")
    if isinstance(value, list):
        return [_utf8_clean(item) for item in value]
    if isinstance(value, dict):
        return {_utf8_clean(key): _utf8_clean(item) for key, item in value.items()}
    return value


class ChatClient:
    def __init__(self, api_key: str, base_url: str, model: str, http: httpx.Client):
        try:
            parts = urlsplit(base_url)
        except ValueError:
            raise LLMError("Invalid LLM base URL.") from None
        if parts.scheme != "https" and not (parts.scheme == "http" and _loopback(parts.hostname)):
            raise LLMError("LLM base URL must use HTTPS, except for loopback development endpoints.")
        self._key = api_key
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._http = http
        self.input_tokens = 0
        self.output_tokens = 0

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        request = {"model": self._model, "messages": messages}
        if tools:
            request["tools"] = tools
        try:
            response = self._http.post(
                self._url, headers={"Authorization": f"Bearer {self._key}"},
                json=_utf8_clean(request), timeout=180,
            )
            response.raise_for_status()
            payload = response.json()
            message = payload["choices"][0]["message"]
            usage = payload.get("usage")
            if isinstance(usage, dict):
                try:
                    self.input_tokens += int(usage.get("prompt_tokens") or 0)
                    self.output_tokens += int(usage.get("completion_tokens") or 0)
                except (TypeError, ValueError):
                    pass
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"LLM provider returned HTTP {exc.response.status_code}.") from None
        except httpx.RequestError:
            raise LLMError("Could not reach the LLM provider or the request timed out.") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise LLMError("The LLM provider returned an invalid Chat Completions response.") from None
        if not isinstance(message, dict):
            raise LLMError("The LLM provider returned an invalid assistant message.")
        return message
