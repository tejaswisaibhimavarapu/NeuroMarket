import concurrent.futures
import logging
import os
import sys
import time
from typing import Any, Type

from fastapi import HTTPException
from google import genai
from pydantic import BaseModel

from . import config

logger = logging.getLogger("neuromarket")
gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"]) if os.getenv("GEMINI_API_KEY") else None


class GeminiTimeoutError(Exception):
    pass


class GeminiProviderError(Exception):
    pass


def _client() -> Any:
    main = sys.modules.get("backend.main")
    return getattr(main, "gemini_client", gemini_client) if main else gemini_client


def require_gemini() -> Any:
    client = _client()
    if client is None:
        raise HTTPException(status_code=503, detail="GEMINI_API_KEY is not configured")
    return client


def _transient(error: Exception) -> bool:
    return isinstance(error, (TimeoutError, ConnectionError)) or getattr(error, "status_code", None) in {429, 500, 502, 503, 504}


def call_gemini_with_retry(prompt: str, schema: Type[BaseModel], client: Any) -> Any:
    timeout = getattr(sys.modules.get("backend.main"), "GEMINI_TIMEOUT_SECONDS", config.GEMINI_TIMEOUT_SECONDS)
    for attempt in range(config.GEMINI_MAX_RETRIES + 1):
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        future = executor.submit(client.models.generate_content, model=config.GEMINI_MODEL, contents=prompt, config={"response_mime_type": "application/json", "response_schema": schema})
        try:
            response = future.result(timeout=timeout)
            executor.shutdown(wait=False, cancel_futures=True)
            return response
        except concurrent.futures.TimeoutError as exc:
            future.cancel()
            executor.shutdown(wait=False, cancel_futures=True)
            raise GeminiTimeoutError from exc
        except Exception as exc:
            executor.shutdown(wait=False, cancel_futures=True)
            if attempt < config.GEMINI_MAX_RETRIES and _transient(exc):
                time.sleep(0.25 * (2 ** attempt))
                continue
            raise GeminiProviderError from exc


def generate_structured(prompt: str, schema: Type[BaseModel], client: Any) -> BaseModel:
    import json
    try:
        response = call_gemini_with_retry(prompt, schema, client)
    except GeminiTimeoutError as exc:
        logger.error("Gemini request timed out")
        raise HTTPException(status_code=504, detail="AI provider request timed out") from exc
    except GeminiProviderError as exc:
        logger.error("Gemini request failed after retries")
        raise HTTPException(status_code=502, detail="AI provider request failed") from exc
    try:
        payload = getattr(response, "parsed", None) or json.loads(response.text)
        return payload if isinstance(payload, schema) else schema.model_validate(payload)
    except (AttributeError, TypeError, ValueError, json.JSONDecodeError) as exc:
        logger.error("Gemini returned invalid structured output")
        raise HTTPException(status_code=502, detail="AI provider returned invalid structured output") from exc
