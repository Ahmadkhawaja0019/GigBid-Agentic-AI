"""Guarded live adapter. OAuth setup and tool mapping require user account consent.

This adapter deliberately refuses writes until the official server's available tool
schemas have been discovered and mapped. It never uses browser automation.
"""
class UpworkLiveAdapter:
    def __init__(self, token: str | None = None):
        self.token = token
    def _unconfigured(self, *args, **kwargs):
        raise RuntimeError("Live Upwork MCP OAuth and tool mapping are not configured")
    search_jobs = get_job = get_client_history = get_connects = list_messages = _unconfigured
    create_proposal_draft = submit_proposal = send_message = _unconfigured
