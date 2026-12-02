import asyncio
import os
import sys
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters


def test_stdio_roundtrip(proj):
    src = os.path.join(os.path.dirname(__file__), "..", "src")
    params = StdioServerParameters(command=sys.executable, args=["-m", "repo_autopsy_mcp.server"], env={**os.environ, "PYTHONPATH": src, "REPO_AUTOPSY_OFFLINE": "1"})

    async def go():
        async with Client(params) as c:
            r = await c.call_tool("quality_report", {"path": str(proj), "use_external_tools": False})
            return r
    r = asyncio.run(go())
    assert not r.is_error
