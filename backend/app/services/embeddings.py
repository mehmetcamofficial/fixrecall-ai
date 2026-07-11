import hashlib
import json
import math
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from functools import lru_cache
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import (
    ClientError,
    ConnectionClosedError,
    ConnectTimeoutError,
    EndpointConnectionError,
    HTTPClientError,
    ReadTimeoutError,
)

from app.core.config import get_settings

EMBEDDING_DIMENSIONS = 1536


class EmbeddingProvider(ABC):
    """Port for local embeddings now and AWS Bedrock later."""

    dimensions = EMBEDDING_DIMENSIONS

    @abstractmethod
    def embed(self, text: str) -> list[float]: ...


class HashingEmbeddingProvider(EmbeddingProvider):
    """Deterministic, dependency-free baseline; replace with Bedrock in production."""

    def embed(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        for token in re.findall(r"[\w'-]+", text.casefold()):
            digest = hashlib.sha256(token.encode()).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            vector[index] += 1.0 if digest[4] & 1 else -1.0
        norm = math.sqrt(sum(value * value for value in vector))
        return [value / norm for value in vector] if norm else vector


class EmbeddingProviderError(RuntimeError):
    pass


class EmbeddingConfigurationError(EmbeddingProviderError):
    pass


TRANSIENT_ERROR_CODES = {
    "InternalServerException", "ModelNotReadyException", "ModelTimeoutException",
    "ServiceUnavailableException", "ThrottlingException", "TooManyRequestsException",
}
TRANSIENT_CONNECTION_ERRORS = (
    ConnectionClosedError, ConnectTimeoutError, EndpointConnectionError,
    HTTPClientError, ReadTimeoutError,
)


class BedrockEmbeddingProvider(EmbeddingProvider):
    """Amazon Titan-compatible Bedrock Runtime embedding adapter."""

    def __init__(
        self,
        region: str,
        model_id: str,
        *,
        client: Any | None = None,
        max_attempts: int = 3,
        base_backoff_seconds: float = 0.25,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        if not region.strip() or not model_id.strip():
            raise EmbeddingConfigurationError("AWS_REGION and BEDROCK_EMBEDDING_MODEL_ID are required for Bedrock embeddings")
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        self.region = region
        self.model_id = model_id
        self.max_attempts = max_attempts
        self.base_backoff_seconds = base_backoff_seconds
        self.sleep = sleep
        self.client = client or boto3.client(
            "bedrock-runtime",
            region_name=region,
            config=Config(
                connect_timeout=3,
                read_timeout=10,
                retries={"total_max_attempts": 1, "mode": "standard"},
                user_agent_extra="fixrecall-memory-engine",
            ),
        )

    def embed(self, text: str) -> list[float]:
        if not text.strip():
            raise EmbeddingProviderError("Bedrock embedding input cannot be empty")
        for attempt in range(self.max_attempts):
            try:
                response = self.client.invoke_model(
                    modelId=self.model_id,
                    accept="application/json",
                    contentType="application/json",
                    body=json.dumps({"inputText": text}).encode(),
                )
                return self._parse_response(response)
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "Unknown")
                if code not in TRANSIENT_ERROR_CODES or attempt == self.max_attempts - 1:
                    raise EmbeddingProviderError(f"Bedrock embedding request failed ({code})") from exc
            except TRANSIENT_CONNECTION_ERRORS as exc:
                if attempt == self.max_attempts - 1:
                    raise EmbeddingProviderError("Bedrock embedding request failed after transient connection errors") from exc
            if self.base_backoff_seconds:
                self.sleep(self.base_backoff_seconds * (2**attempt))
        raise EmbeddingProviderError("Bedrock embedding retry budget exhausted")

    def _parse_response(self, response: dict[str, Any]) -> list[float]:
        try:
            payload = json.loads(response["body"].read())
            raw_embedding = payload["embedding"]
            embedding = [float(value) for value in raw_embedding]
        except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
            raise EmbeddingProviderError("Bedrock returned an invalid embedding response") from exc
        if len(embedding) != self.dimensions:
            raise EmbeddingConfigurationError(
                f"Bedrock model {self.model_id!r} returned {len(embedding)} dimensions; "
                f"FixRecall requires exactly {self.dimensions}"
            )
        if not all(math.isfinite(value) for value in embedding):
            raise EmbeddingProviderError("Bedrock returned non-finite embedding values")
        return embedding


@lru_cache
def get_embedding_provider() -> EmbeddingProvider:
    settings = get_settings()
    if settings.embedding_provider == "local":
        return HashingEmbeddingProvider()
    return BedrockEmbeddingProvider(
        region=settings.aws_region,
        model_id=settings.bedrock_embedding_model_id,
    )
