import asyncio
import json
from mcp.client import Client
from repo_autopsy_mcp.server import mcp

TOOLS = {"scan_complexity", "scan_cycles", "scan_security", "scan_secrets", "scan_dependencies", "verify_architecture_claims", "quality_report"}


def test_tools_over_mcp(proj):
    async def go():
        async with Client(mcp) as c:
            names = {t.name for t in (await c.list_tools()).tools}
            res = await c.call_tool("scan_cycles", {"path": str(proj)})
            bad = await c.call_tool("scan_cycles", {"path": str(proj / "nope")})
            return names, res, bad
    names, res, bad = asyncio.run(go())
    assert TOOLS <= names
    assert not res.is_error and "app/a.py" in json.dumps(res.structured_content or res.content[0].text)
    assert bad.is_error
