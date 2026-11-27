from fastapi.testclient import TestClient
from apps.api.main import app


def test_login_inbox_approval_and_recovery(monkeypatch,tmp_path):
    monkeypatch.setenv("GIGBID_INPROCESS","1")
    monkeypatch.setenv("GIGBID_REVIEWER_USER","reviewer")
    monkeypatch.setenv("GIGBID_REVIEWER_PASSWORD","test-secret")
    monkeypatch.setenv("GIGBID_SIM_DB",str(tmp_path/"sim.sqlite"))
    monkeypatch.setenv("GIGBID_AUDIT_PATH",str(tmp_path/"audit.jsonl"))
    with TestClient(app) as client:
        assert client.get("/jobs").status_code == 401
        r=client.post("/auth/login",json={"username":"reviewer","password":"test-secret"})
        token=r.json()["token"]
        headers={"Authorization":"Bearer "+token}
        assert len(client.get("/jobs",headers=headers).json()) >= 6
        run=client.post("/runs/j-101",json={"persona":"web_developer"},headers=headers)
        assert run.status_code == 200,run.text
        body=run.json()
        assert body["status"]=="awaiting_approval" and body["interrupts"]
        fetched=client.get("/runs/"+body["thread_id"],headers=headers).json()
        assert fetched["interrupts"]
        approved=client.post("/approvals/"+body["thread_id"],
                             json={"action":"approve"},headers=headers)
        assert approved.status_code==200,approved.text
        assert approved.json()["status"]=="submitted"
        assert client.get("/analytics",headers=headers).json()["connects_balance"]==52


def test_rejection_requires_reason(monkeypatch,tmp_path):
    monkeypatch.setenv("GIGBID_INPROCESS","1")
    monkeypatch.setenv("GIGBID_REVIEWER_USER","another")
    monkeypatch.setenv("GIGBID_REVIEWER_PASSWORD","secret")
    monkeypatch.setenv("GIGBID_SIM_DB",str(tmp_path/"sim.sqlite"))
    with TestClient(app) as client:
        token=client.post("/auth/login",json={"username":"another","password":"secret"}).json()["token"]
        headers={"Authorization":"Bearer "+token}
        run=client.post("/runs/j-102",json={"persona":"ai_engineer"},headers=headers).json()
        assert client.post("/approvals/"+run["thread_id"],
                           json={"action":"reject","reason":""},headers=headers).status_code==422
        result=client.post("/approvals/"+run["thread_id"],
                           json={"action":"reject","reason":"Not my focus"},headers=headers)
        assert result.json()["status"]=="rejected"
