import json
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class OllamaClient:
    def __init__(self, base_url: str | None = None, model: str | None = None):
        self.base_url = base_url or settings.ollama_base_url
        self.model = model or settings.ollama_model
        self.fallback_model = settings.ollama_fallback_model

    def generate(self, prompt: str, model: str | None = None) -> str:
        model = model or self.model
        response = httpx.post(
            f"{self.base_url}/api/generate",
            json={"model": model, "prompt": prompt, "stream": False},
            timeout=120.0,
        )
        response.raise_for_status()
        return response.json()["response"]

    def extract_structured(
        self,
        prompt: str,
        schema: type[T],
        model: str | None = None,
    ) -> T:
        """Extract structured data using Ollama's JSON schema enforcement."""
        model = model or self.model
        json_schema = schema.model_json_schema()

        try:
            result = self._call_with_schema(prompt, json_schema, model)
            return schema.model_validate(result)
        except Exception as e:
            logger.warning(f"Primary model failed: {e}, trying fallback")
            result = self._call_with_schema(prompt, json_schema, self.fallback_model)
            return schema.model_validate(result)

    def _call_with_schema(self, prompt: str, schema: dict, model: str) -> dict:
        response = httpx.post(
            f"{self.base_url}/api/generate",
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "format": schema,
            },
            timeout=180.0,
        )
        response.raise_for_status()
        raw = response.json()["response"]
        return json.loads(raw)

    async def agenerate(self, prompt: str, model: str | None = None) -> str:
        model = model or self.model
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={"model": model, "prompt": prompt, "stream": False},
                timeout=120.0,
            )
            response.raise_for_status()
            return response.json()["response"]

    async def aextract_structured(
        self,
        prompt: str,
        schema: type[T],
        model: str | None = None,
    ) -> T:
        """Async version of extract_structured."""
        model = model or self.model
        json_schema = schema.model_json_schema()

        try:
            result = await self._acall_with_schema(prompt, json_schema, model)
            return schema.model_validate(result)
        except Exception as e:
            logger.warning(f"Primary model failed: {e}, trying fallback")
            result = await self._acall_with_schema(prompt, json_schema, self.fallback_model)
            return schema.model_validate(result)

    async def _acall_with_schema(self, prompt: str, schema: dict, model: str) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": model,
                    "prompt": prompt,
                    "stream": False,
                    "format": schema,
                },
                timeout=180.0,
            )
            response.raise_for_status()
            raw = response.json()["response"]
            return json.loads(raw)

    def is_available(self) -> bool:
        try:
            response = httpx.get(f"{self.base_url}/api/tags", timeout=5.0)
            return response.status_code == 200
        except Exception:
            return False
