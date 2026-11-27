import asyncio
import os
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command
from agent.graphs.bid_graph import build


def test_bid_requires_approval_and_idempotent_submit(tmp_path, monkeypatch):
    monkeypatch.setenv("GIGBID_INPROCESS", "1")
    monkeypatch.setenv("GIGBID_SIM_DB", str(tmp_path / "sim.sqlite"))
    monkeypatch.setenv("GIGBID_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    async def scenario():
        graph = build(MemorySaver())
        config = {"configurable": {"thread_id": "bid:test:web:j-101"}}
        await graph.ainvoke({"tenant_id": "test", "persona": "web_developer",
                             "job_id": "j-101", "events": [], "revision_count": 0}, config)
        state = await graph.aget_state(config)
        assert state.values["status"] == "awaiting_approval"
        assert state.tasks[0].interrupts
        from gigsim.app import connects
        assert connects("test")["balance"] == 60
        await graph.ainvoke(Command(resume={"action": "approve"}), config)
        state = await graph.aget_state(config)
        assert state.values["status"] == "submitted"
        assert connects("test")["balance"] == 52
        from mcp_servers.marketplace.adapters.gigsim import LocalSimulatorAdapter
        port = LocalSimulatorAdapter()
        key = "test:j-101"
        duplicate = port.submit_proposal("test", "j-101:draft-test", key + ":submit")
        assert duplicate["status"] == "submitted"
        assert connects("test")["balance"] == 52
    asyncio.run(scenario())


def test_scam_and_injection_are_skipped(tmp_path, monkeypatch):
    monkeypatch.setenv("GIGBID_INPROCESS", "1")
    monkeypatch.setenv("GIGBID_SIM_DB", str(tmp_path / "sim.sqlite"))
    async def scenario():
        graph = build(MemorySaver())
        config = {"configurable": {"thread_id": "bid:test:data:j-103"}}
        await graph.ainvoke({"tenant_id": "test", "persona": "data_analyst",
                             "job_id": "j-103", "events": [], "revision_count": 0}, config)
        state = await graph.aget_state(config)
        assert state.values["status"] == "skipped"
        assert state.values["analyses"]["risk"]["injected_instruction"]
        assert not state.tasks
    asyncio.run(scenario())
