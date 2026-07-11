import json
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from functools import lru_cache
from typing import Any

import boto3
from botocore.config import Config
from botocore.exceptions import ClientError, ConnectionClosedError, ConnectTimeoutError, EndpointConnectionError, HTTPClientError, ReadTimeoutError

from app.core.config import get_settings
from app.schemas.guardian import CauseAssessment, ReasoningResult
from app.services.embeddings import TRANSIENT_ERROR_CODES

TRANSIENT_CONNECTION_ERRORS = (ConnectionClosedError, ConnectTimeoutError, EndpointConnectionError, HTTPClientError, ReadTimeoutError)


class ReasoningProviderError(RuntimeError): pass
class ReasoningConfigurationError(ReasoningProviderError): pass


class ReasoningProvider(ABC):
    name: str
    development_fallback: bool

    @abstractmethod
    def reason(self, question: str, evidence: dict[str, Any]) -> ReasoningResult: ...


class LocalReasoningProvider(ReasoningProvider):
    name = "local"
    development_fallback = True

    def reason(self, question: str, evidence: dict[str, Any]) -> ReasoningResult:
        memories = evidence.get("memories", [])
        ids = [item["memory_id"] for item in memories[:3]]
        return ReasoningResult(
            summary="Development fallback: recorded history was retrieved, but no model diagnosis was performed.",
            possible_causes=[CauseAssessment(cause="A prior recorded issue may be related and requires professional confirmation.", confidence=0.45, evidence_memory_ids=ids)] if ids else [],
            safe_checks=["Check for visible, external changes without opening the device.", "Stop use if symptoms worsen or any unsafe condition appears."],
            requires_professional_service=False,
            recommended_next_action="Review the cited history and arrange qualified service if the issue persists.", confidence=0.4,
        )


class BedrockReasoningProvider(ReasoningProvider):
    name = "bedrock"
    development_fallback = False

    def __init__(self, region: str, model_id: str, *, client: Any | None = None, max_attempts: int = 3, base_backoff_seconds: float = .25, sleep: Callable[[float], None] = time.sleep):
        if not region.strip() or not model_id.strip():
            raise ReasoningConfigurationError("AWS_REGION and BEDROCK_REASONING_MODEL_ID are required")
        self.model_id, self.max_attempts, self.base_backoff_seconds, self.sleep = model_id, max_attempts, base_backoff_seconds, sleep
        self.client = client or boto3.client("bedrock-runtime", region_name=region, config=Config(connect_timeout=3, read_timeout=20, retries={"total_max_attempts": 1, "mode": "standard"}, user_agent_extra="fixrecall-guardian"))

    def reason(self, question: str, evidence: dict[str, Any]) -> ReasoningResult:
        payload = json.dumps({"question": question, "evidence": evidence}, default=str)
        for attempt in range(self.max_attempts):
            try:
                response = self.client.converse(
                    modelId=self.model_id,
                    system=[{"text": "Return only JSON matching the requested Guardian reasoning schema. Never claim certainty or propose dangerous repair instructions."}],
                    messages=[{"role": "user", "content": [{"text": payload}]}],
                    inferenceConfig={"maxTokens": 1200, "temperature": 0},
                )
                return self._parse(response)
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code", "Unknown")
                if code not in TRANSIENT_ERROR_CODES or attempt == self.max_attempts - 1:
                    raise ReasoningProviderError(f"Bedrock reasoning request failed ({code})") from exc
            except TRANSIENT_CONNECTION_ERRORS as exc:
                if attempt == self.max_attempts - 1:
                    raise ReasoningProviderError("Bedrock reasoning request failed after transient connection errors") from exc
            self.sleep(self.base_backoff_seconds * (2**attempt))
        raise ReasoningProviderError("Bedrock reasoning retry budget exhausted")

    def _parse(self, response: dict[str, Any]) -> ReasoningResult:
        try:
            blocks = response["output"]["message"]["content"]
            text = next(block["text"] for block in blocks if "text" in block)
            return ReasoningResult.model_validate_json(text)
        except Exception as exc:
            raise ReasoningProviderError("Bedrock returned invalid structured Guardian JSON") from exc


@lru_cache
def get_reasoning_provider() -> ReasoningProvider:
    settings = get_settings()
    if settings.reasoning_provider == "local": return LocalReasoningProvider()
    return BedrockReasoningProvider(settings.aws_region, settings.bedrock_reasoning_model_id)
