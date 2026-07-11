import uuid

from sqlalchemy import func, select

from app.models import AgentAction, Incident, Memory, RepairEvent
from app.services.recurrence import detect_recurrence


def asset(client, **extra):
    body={"asset_type":"Appliance","brand":"Miele","model":"W1", **extra}
    return client.post("/api/v1/assets", json=body).json()


def test_guardian_local_analysis_and_audit(client, db_session):
    item=asset(client, warranty_end_date="2099-01-01")
    response=client.post(f"/api/v1/assets/{item['id']}/guardian/analyze", json={"question":"Why is it noisy?"})
    assert response.status_code == 200
    data=response.json()
    assert data["provider"] == "local" and data["development_fallback"] is True
    assert data["warranty"]["status"] == "active"
    assert data["evidence"]
    assert data["external_action_requires_approval"] is True
    audit=db_session.scalar(select(AgentAction).where(AgentAction.action_name=="guardian.analyze"))
    assert audit.output_data["success"] is True
    assert "question" not in audit.input_data


def test_guardian_validation_and_scope(client):
    missing="00000000-0000-4000-8000-000000000099"
    assert client.post(f"/api/v1/assets/{missing}/guardian/analyze", json={"question":"noise"}).status_code == 404
    item=asset(client)
    assert client.post(f"/api/v1/assets/{item['id']}/guardian/analyze", json={"question":""}).status_code == 422
    assert client.post(f"/api/v1/assets/{item['id']}/guardian/analyze", json={"question":"noise","max_memories":21}).status_code == 422


def test_guardian_safety_and_observation_opt_in(client, db_session):
    item=asset(client)
    unsafe=client.post(f"/api/v1/assets/{item['id']}/guardian/analyze", json={"question":"There is smoke and a burning smell","save_observation":False}).json()
    assert unsafe["requires_professional_service"] is True
    assert "Stop using" in unsafe["safety_warning"]
    assert unsafe["observation_memory_id"] is None
    saved=client.post(f"/api/v1/assets/{item['id']}/guardian/analyze", json={"question":"Summarize history","save_observation":True}).json()
    assert saved["observation_memory_id"]
    assert db_session.scalar(select(func.count()).select_from(Memory).where(Memory.memory_type=="ai_observation")) == 1


def test_recurrence_requires_structured_evidence():
    incident_id=uuid.uuid4()
    one=Incident(id=incident_id, asset_id=uuid.uuid4(), title="Noise", category="mechanical", resolved=True)
    assert detect_recurrence([one], [], []).detected is False
    two=Incident(id=uuid.uuid4(), asset_id=one.asset_id, title="Noise again", category="mechanical", resolved=False)
    result=detect_recurrence([one,two], [], [])
    assert result.detected is True and result.count == 2
    repair=RepairEvent(id=uuid.uuid4(), incident_id=incident_id, event_type="repair", successful=False)
    assert detect_recurrence([one], [repair], []).detected is True
    repeated=[RepairEvent(id=uuid.uuid4(), incident_id=incident_id, event_type="repair", part_replaced="bearing"), RepairEvent(id=uuid.uuid4(), incident_id=two.id, event_type="repair", part_replaced="Bearing")]
    assert "same repair part" in detect_recurrence([one,two], repeated, []).explanation
