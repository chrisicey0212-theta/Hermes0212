import httpx


class LLMError(RuntimeError):
    pass


class ChatClient:
    def __init__(self, api_key: str, base_url: str, model: str, http: httpx.Client):
        self._key = api_key
        self._url = base_url.rstrip("/") + "/chat/completions"
        self._model = model
        self._http = http

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> dict:
        request = {"model": self._model, "messages": messages}
        if tools:
            request["tools"] = tools
        try:
            response = self._http.post(
                self._url, headers={"Authorization": f"Bearer {self._key}"}, json=request, timeout=180
            )
            response.raise_for_status()
            message = response.json()["choices"][0]["message"]
        except httpx.HTTPStatusError as exc:
            raise LLMError(f"LLM provider returned HTTP {exc.response.status_code}.") from None
        except httpx.RequestError:
            raise LLMError("Could not reach the LLM provider or the request timed out.") from None
        except (KeyError, IndexError, TypeError, ValueError):
            raise LLMError("The LLM provider returned an invalid Chat Completions response.") from None
        if not isinstance(message, dict):
            raise LLMError("The LLM provider returned an invalid assistant message.")
        return message
