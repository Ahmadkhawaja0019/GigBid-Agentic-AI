from __future__ import annotations
import os
import httpx


class GigSimAdapter:
    def __init__(self, base_url: str | None = None):
        self.base_url = base_url or os.getenv("GIGBID_SIM_URL", "http://localhost:8010")

    def _call(self, method: str, path: str, **kwargs):
        with httpx.Client(base_url=self.base_url, timeout=10) as client:
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response.json()

    def search_jobs(self, query=""): return self._call("GET", "/jobs", params={"q": query})
    def get_job(self, job_id): return self._call("GET", f"/jobs/{job_id}")
    def get_client_history(self, client_id): return self._call("GET", f"/clients/{client_id}")
    def get_connects(self, tenant_id): return self._call("GET", f"/connects/{tenant_id}")["balance"]
    def list_messages(self, tenant_id): return self._call("GET", f"/messages/{tenant_id}")

    def create_proposal_draft(self, tenant_id, job_id, text, key, dry_run=False):
        return self._call("POST", "/drafts", json={"tenant": tenant_id, "job_id": job_id,
                          "text": text, "key": key, "dry_run": dry_run})

    def submit_proposal(self, tenant_id, draft_id, key, dry_run=False):
        return self._call("POST", "/submit", json={"tenant": tenant_id, "draft_id": draft_id,
                          "key": key, "dry_run": dry_run})

    def send_message(self, tenant_id, conversation_id, text, key, dry_run=False):
        return self._call("POST", "/messages", json={"tenant": tenant_id,
                          "conversation_id": conversation_id, "text": text,
                          "key": key, "dry_run": dry_run})


class LocalSimulatorAdapter:
    """In-process test transport, using the same simulator functions and SQLite effects."""
    def search_jobs(self, query=""):
        from gigsim.app import search_jobs
        return search_jobs(query)
    def get_job(self, job_id):
        from gigsim.app import get_job
        return get_job(job_id)
    def get_client_history(self, client_id):
        from gigsim.app import client
        return client(client_id)
    def get_connects(self, tenant_id):
        from gigsim.app import connects
        return connects(tenant_id)["balance"]
    def list_messages(self, tenant_id):
        from gigsim.app import messages
        return messages(tenant_id)
    def create_proposal_draft(self, tenant_id, job_id, text, key, dry_run=False):
        from gigsim.app import create_draft, Write
        return create_draft(Write(tenant=tenant_id, job_id=job_id, text=text, key=key,
                                  dry_run=dry_run))
    def submit_proposal(self, tenant_id, draft_id, key, dry_run=False):
        from gigsim.app import submit, Write
        return submit(Write(tenant=tenant_id, draft_id=draft_id, key=key, dry_run=dry_run))
    def send_message(self, tenant_id, conversation_id, text, key, dry_run=False):
        from gigsim.app import send_message, Write
        return send_message(Write(tenant=tenant_id, conversation_id=conversation_id,
                                  text=text, key=key, dry_run=dry_run))
