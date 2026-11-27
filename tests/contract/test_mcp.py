import asyncio
from mcp import Client
from mcp_servers.portfolio.server import mcp as portfolio
from mcp_servers.marketplace.server import mcp as marketplace
from mcp_servers.workspace.server import mcp as workspace


def test_tool_schemas():
    async def scenario():
        expected=[(portfolio,{"search_evidence","get_case_study","list_skills"}),
                  (marketplace,{"search_jobs","get_job","get_client_history",
                                "get_connects_balance","list_messages",
                                "create_proposal_draft","submit_proposal","send_message"}),
                  (workspace,{"free_slots","tentative_hold","create_email_draft"})]
        for server,names in expected:
            async with Client(server) as client:
                found={tool.name:tool for tool in (await client.list_tools()).tools}
                assert names<=found.keys()
                for name in names:
                    assert found[name].input_schema
                if server is marketplace:
                    assert found["submit_proposal"].annotations.idempotent_hint
                    assert found["get_job"].annotations.read_only_hint
    asyncio.run(scenario())
