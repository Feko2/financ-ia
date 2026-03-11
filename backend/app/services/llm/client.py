import json
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMClient:
    """Unified LLM client that dispatches to OpenAI or Ollama based on config."""

    def __init__(self):
        self.provider = settings.llm_provider
        if self.provider == "openai":
            self._client = OpenAIClient()
        else:
            self._client = OllamaClient()
        self.model = self._client.model

    def generate(self, prompt: str) -> str:
        return self._client.generate(prompt)

    def extract_structured(self, prompt: str, schema: type[T]) -> T:
        return self._client.extract_structured(prompt, schema)

    async def agenerate(self, prompt: str) -> str:
        return await self._client.agenerate(prompt)

    async def aextract_structured(self, prompt: str, schema: type[T]) -> T:
        return await self._client.aextract_structured(prompt, schema)

    def is_available(self) -> bool:
        return self._client.is_available()


class OpenAIClient:
    """OpenAI API client with structured output support."""

    def __init__(self):
        self.api_key = settings.openai_api_key
        self.model = settings.openai_model
        self.base_url = "https://api.openai.com/v1"

    def _headers(self) -> dict:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def generate(self, prompt: str) -> str:
        return self._post_with_retry({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        })

    def extract_structured(self, prompt: str, schema: type[T]) -> T:
        json_schema = schema.model_json_schema()
        _clean_schema(json_schema)

        raw = self._post_with_retry({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "strict": True,
                    "schema": json_schema,
                },
            },
        })
        return schema.model_validate(json.loads(raw))

    def _post_with_retry(self, body: dict, max_retries: int = 5) -> str:
        import time
        for attempt in range(max_retries):
            response = httpx.post(
                f"{self.base_url}/chat/completions",
                headers=self._headers(),
                json=body,
                timeout=120.0,
            )
            if response.status_code == 429:
                wait = min(2 ** attempt * 5, 60)
                logger.warning(f"Rate limited, waiting {wait}s (attempt {attempt + 1})")
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response.json()["choices"][0]["message"]["content"]
        response.raise_for_status()
        return ""

    async def agenerate(self, prompt: str) -> str:
        return await self._apost_with_retry({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3,
        })

    async def aextract_structured(self, prompt: str, schema: type[T]) -> T:
        json_schema = schema.model_json_schema()
        _clean_schema(json_schema)

        raw = await self._apost_with_retry({
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.2,
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": schema.__name__,
                    "strict": True,
                    "schema": json_schema,
                },
            },
        })
        return schema.model_validate(json.loads(raw))

    async def _apost_with_retry(self, body: dict, max_retries: int = 5) -> str:
        import asyncio
        async with httpx.AsyncClient() as client:
            for attempt in range(max_retries):
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers=self._headers(),
                    json=body,
                    timeout=120.0,
                )
                if response.status_code == 429:
                    wait = min(2 ** attempt * 5, 60)
                    logger.warning(f"Rate limited, waiting {wait}s (attempt {attempt + 1})")
                    await asyncio.sleep(wait)
                    continue
                response.raise_for_status()
                return response.json()["choices"][0]["message"]["content"]
        response.raise_for_status()
        return ""

    def is_available(self) -> bool:
        try:
            response = httpx.get(
                f"{self.base_url}/models",
                headers=self._headers(),
                timeout=5.0,
            )
            return response.status_code == 200
        except Exception:
            return False


class OllamaClient:
    """Local Ollama client (fallback for offline/local development)."""

    def __init__(self):
        self.base_url = settings.ollama_base_url
        self.model = settings.ollama_model

    def generate(self, prompt: str) -> str:
        response = httpx.post(
            f"{self.base_url}/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False},
            timeout=600.0,
        )
        response.raise_for_status()
        return response.json()["response"]

    def extract_structured(self, prompt: str, schema: type[T]) -> T:
        json_schema = schema.model_json_schema()
        response = httpx.post(
            f"{self.base_url}/api/generate",
            json={
                "model": self.model,
                "prompt": prompt,
                "stream": False,
                "format": json_schema,
            },
            timeout=600.0,
        )
        response.raise_for_status()
        raw = response.json()["response"]
        return schema.model_validate(json.loads(raw))

    async def agenerate(self, prompt: str) -> str:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=600.0,
            )
            response.raise_for_status()
            return response.json()["response"]

    async def aextract_structured(self, prompt: str, schema: type[T]) -> T:
        json_schema = schema.model_json_schema()
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": json_schema,
                },
                timeout=600.0,
            )
            response.raise_for_status()
            raw = response.json()["response"]
            return schema.model_validate(json.loads(raw))

    def is_available(self) -> bool:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False


_STRIP_KEYS = {"title", "default", "examples", "minimum", "maximum",
               "exclusiveMinimum", "exclusiveMaximum", "multipleOf",
               "minLength", "maxLength", "pattern", "minItems", "maxItems"}


def _clean_schema(schema: dict) -> None:
    """Make a Pydantic JSON schema compatible with OpenAI structured outputs (strict mode).

    Requirements: additionalProperties=false on all objects, all props in required,
    no unsupported validation keywords.
    """
    for key in _STRIP_KEYS:
        schema.pop(key, None)

    if schema.get("type") == "object":
        schema["additionalProperties"] = False
        props = schema.get("properties", {})
        for prop in props.values():
            _clean_schema(prop)
        schema["required"] = list(props.keys())

    if "items" in schema:
        _clean_schema(schema["items"])

    if "$defs" in schema:
        for defn in schema["$defs"].values():
            _clean_schema(defn)

    if "anyOf" in schema:
        for variant in schema["anyOf"]:
            _clean_schema(variant)
