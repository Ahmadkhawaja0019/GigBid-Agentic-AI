"""Scheduled scout worker. The durable run queue needs Redis in deployment."""
from __future__ import annotations
import asyncio
import json
import os
from datetime import datetime, timezone
from agent.mcp_client import call

async def main():
    import redis.asyncio as redis
    client = redis.from_url(os.getenv("GIGBID_REDIS_URL","redis://redis:6379/0"))
    while True:
        try:
            # A lease prevents duplicate scouts across worker replicas.
            bucket = datetime.now(timezone.utc).strftime("%Y%m%d%H")
            if await client.set(f"scout:{bucket}", "1", nx=True, ex=7200):
                jobs = await call("scout","search_jobs",{"query":""})
                for job in jobs:
                    await client.sadd("gigbid:discovered", job["id"])
                print(json.dumps({"event":"scout","count":len(jobs),"hour":bucket}),flush=True)
        except Exception as exc:
            print(json.dumps({"event":"scout_error","reason":type(exc).__name__}),flush=True)
        await asyncio.sleep(3600)

if __name__=="__main__":
    asyncio.run(main())
