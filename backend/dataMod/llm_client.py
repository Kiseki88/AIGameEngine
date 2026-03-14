# llm_client.py
from typing import List, Dict, Optional, Iterator
import requests
import json

class LlamaCppClient:
    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8080/v1/chat/completions",
        default_model: str = "qwen2.5-7b-instruct",
        default_temperature: float = 0.7,
        default_max_tokens: int = 1024,
        timeout: int = 120,
    ):
        self.base_url = base_url
        self.default_model = default_model
        self.default_temperature = default_temperature
        self.default_max_tokens = default_max_tokens
        self.timeout = timeout
        self.session = requests.Session()  # reuse connection

    def _build_payload(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        system_prompt: Optional[str] = None,
    ) -> dict:
        payload = {
            "model": self.default_model,
            "messages": messages.copy(),
            "temperature": temperature or self.default_temperature,
            "max_tokens": max_tokens or self.default_max_tokens,
            "stream": stream,
        }
        if system_prompt:
            payload["messages"].insert(0, {"role": "system", "content": system_prompt})
        return payload

    def complete(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
    ) -> str:
        payload = self._build_payload(messages, temperature, max_tokens, False, system_prompt)
        resp = self.session.post(self.base_url, json=payload, timeout=self.timeout)
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()

    def stream(
        self,
        messages: List[Dict[str, str]],
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
        system_prompt: Optional[str] = None,
    ) -> Iterator[str]:
        payload = self._build_payload(messages, temperature, max_tokens, True, system_prompt)
        with self.session.post(self.base_url, json=payload, stream=True, timeout=self.timeout) as r:
            r.raise_for_status()
            for line in r.iter_lines():
                if not line:
                    continue
                decoded = line.decode("utf-8").strip()
                if decoded.startswith("data: "):
                    chunk = decoded[6:]
                    if chunk == "[DONE]":
                        return
                    try:
                        data = json.loads(chunk)
                        content = data.get("choices", [{}])[0].get("delta", {}).get("content")
                        if content:
                            yield content
                    except json.JSONDecodeError:
                        pass

    def chat(self, user_input: str, history: List[Dict[str, str]] = None) -> str:
        """Convenience method with automatic history management"""
        messages = history or []
        messages.append({"role": "user", "content": user_input})
        response = self.complete(messages)
        messages.append({"role": "assistant", "content": response})
        return response, messages  # return new response + updated history