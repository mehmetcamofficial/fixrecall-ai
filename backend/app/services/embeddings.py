import hashlib
import math
import re
from abc import ABC, abstractmethod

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


embedding_provider: EmbeddingProvider = HashingEmbeddingProvider()
