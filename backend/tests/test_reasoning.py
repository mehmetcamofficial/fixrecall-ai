from botocore.exceptions import ClientError
import pytest

from app.services.reasoning import BedrockReasoningProvider, ReasoningProviderError


VALID='{"summary":"Recorded issue.","possible_causes":[],"safe_checks":[],"requires_professional_service":false,"safety_warning":null,"recommended_next_action":"Monitor.","confidence":0.5}'


class Client:
    def __init__(self, outcomes): self.outcomes=iter(outcomes); self.calls=[]
    def converse(self, **kwargs):
        self.calls.append(kwargs); value=next(self.outcomes)
        if isinstance(value, Exception): raise value
        return value


def response(text=VALID): return {"output":{"message":{"content":[{"text":text}]}}}
def provider(client, **kwargs): return BedrockReasoningProvider("us-east-1","model",client=client,base_backoff_seconds=0,**kwargs)


def test_bedrock_reasoning_success_and_minimal_payload():
    client=Client([response()]); result=provider(client).reason("noise", {"asset":{"model":"W1"}})
    assert result.confidence == .5
    call=client.calls[0]
    assert "DATABASE_URL" not in str(call) and "credentials" not in str(call)
    assert "noise" in str(call) and "W1" in str(call)


def test_bedrock_reasoning_retry_and_denial():
    transient=ClientError({"Error":{"Code":"ThrottlingException","Message":"busy"}},"Converse")
    client=Client([transient,response()]); assert provider(client).reason("noise",{}).summary
    assert len(client.calls)==2
    denied=ClientError({"Error":{"Code":"AccessDeniedException","Message":"no"}},"Converse")
    client=Client([denied])
    with pytest.raises(ReasoningProviderError, match="AccessDeniedException"): provider(client).reason("noise",{})
    assert len(client.calls)==1


def test_bedrock_reasoning_rejects_malformed_json():
    with pytest.raises(ReasoningProviderError, match="invalid structured"):
        provider(Client([response("not-json")])).reason("noise",{})
