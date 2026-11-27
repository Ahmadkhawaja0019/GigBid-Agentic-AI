"""ARQ jobs share Postgres graph checkpoints with the API."""
from __future__ import annotations
import os
from arq import cron
from arq.connections import RedisSettings
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from agent.graphs.bid_graph import build
from agent.mcp_client import call


async def run_bid(ctx, tenant: str, persona: str, job_id: str):
    thread = f"bid:{tenant}:{persona}:{job_id}"
    async with AsyncPostgresSaver.from_conn_string(os.environ["GIGBID_DATABASE_URL"]) as saver:
        await saver.setup()
        graph = build(saver)
        config = {"configurable":{"thread_id":thread}}
        state = await graph.aget_state(config)
        if not state.values:
            await graph.ainvoke({"tenant_id":tenant,"persona":persona,"job_id":job_id,
                                 "events":[],"revision_count":0},config)
    return thread


async def scout(ctx):
    jobs=await call("scout","search_jobs",{"query":""})
    for job in jobs:
        await ctx["redis"].sadd("gigbid:discovered",job["id"])
    return len(jobs)


class WorkerSettings:
    functions=[run_bid]
    cron_jobs=[cron(scout,hour={0,4,8,12,16,20},minute=0)]
    redis_settings=RedisSettings.from_dsn(os.getenv("GIGBID_REDIS_URL","redis://redis:6379/0"))
    max_jobs=2
    job_timeout=180
    max_tries=3
