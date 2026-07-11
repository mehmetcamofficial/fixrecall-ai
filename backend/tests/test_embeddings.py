import io
import json

import pytest
from botocore.exceptions import ClientError, EndpointConnectionError

from app.services.embeddings import (
    BedrockEmbeddingProvider,
    EmbeddingConfigurationError,
    EmbeddingProviderError,
)


class FakeBedrockClient:
    def __init__(self, outcomes):
        self.outcomes = iter(outcomes)
        self.calls = []

    def invoke_model(self, **kwargs):
        self.calls.append(kwargs)
        outcome = next(self.outcomes)
        if isinstance(outcome, Exception):
            raise outcome
        return {"body": io.BytesIO(json.dumps(outcome).encode())}


def provider(client, **kwargs):
    return BedrockEmbeddingProvider(
        "us-east-1", "amazon.titan-embed-text-v1", client=client,
        base_backoff_seconds=0, **kwargs,
    )


def test_bedrock_embedding_and_private_payload() -> None:
    client = FakeBedrockClient([{"embedding": [0.25] * 1536}])
    result = provider(client).embed("safe memory text")
    assert len(result) == 1536
    assert result[0] == 0.25
    request = client.calls[0]
    assert request["modelId"] == "amazon.titan-embed-text-v1"
    assert json.loads(request["body"]) == {"inputText": "safe memory text"}


def test_bedrock_rejects_wrong_dimension() -> None:
    client = FakeBedrockClient([{"embedding": [0.25] * 1024}])
    with pytest.raises(EmbeddingConfigurationError, match="returned 1024 dimensions.*exactly 1536"):
        provider(client).embed("memory")


def test_bedrock_retries_transient_errors_with_bounded_backoff() -> None:
    throttled = ClientError({"Error": {"Code": "ThrottlingException", "Message": "busy"}}, "InvokeModel")
    unavailable = EndpointConnectionError(endpoint_url="https://bedrock-runtime.example")
    client = FakeBedrockClient([throttled, unavailable, {"embedding": [0.5] * 1536}])
    delays = []
    bedrock = BedrockEmbeddingProvider(
        "us-east-1", "amazon.titan-embed-text-v1", client=client,
        max_attempts=3, base_backoff_seconds=0.1, sleep=delays.append,
    )
    assert len(bedrock.embed("memory")) == 1536
    assert len(client.calls) == 3
    assert delays == [0.1, 0.2]


def test_bedrock_does_not_retry_non_transient_errors() -> None:
    denied = ClientError({"Error": {"Code": "AccessDeniedException", "Message": "denied"}}, "InvokeModel")
    client = FakeBedrockClient([denied])
    with pytest.raises(EmbeddingProviderError, match="AccessDeniedException"):
        provider(client).embed("memory")
    assert len(client.calls) == 1


def test_bedrock_rejects_invalid_response() -> None:
    client = FakeBedrockClient([{"notEmbedding": []}])
    with pytest.raises(EmbeddingProviderError, match="invalid embedding response"):
        provider(client).embed("memory")
