"""Small sync client: my agent calls my MCP servers (Gmail, Canvas) through this."""
import asyncio
import json
import sys

from mcp import Client, StdioServerParameters

from mailmate.gmail_server import ROOT


def stdio(module):
    # each server runs as a separate process, tests put in-process servers here
    return StdioServerParameters(command=sys.executable, args=["-m", module], cwd=str(ROOT))


SERVERS = {"gmail": stdio("mailmate.gmail_server"), "canvas": stdio("mailmate.canvas_server")}


def call(server, tool, args):
    async def run():
        async with Client(SERVERS[server]) as client:
            return await client.call_tool(tool, args)

    try:
        result = asyncio.run(run())
    except Exception as e:
        return {"error": f"{server} server is not available: {e}"}
    if result.is_error or not result.content:
        return {"error": f"{tool} failed"}
    return json.loads(result.content[0].text)
