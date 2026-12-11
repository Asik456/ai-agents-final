"""Small sync client: my agent calls my MCP servers (Gmail, Canvas) through this.

Each server is started once and stays connected, so a task with 12 calls does not start
the server 12 times. One background thread runs the async MCP code; my agent stays normal sync code."""
import asyncio
import json
import sys
import threading

from mcp import Client, StdioServerParameters

from mailmate.gmail_server import ROOT

CALL_TIMEOUT = 90  # seconds for one tool call


def stdio(module):
    # each server runs as a separate process, tests put in-process servers here
    return StdioServerParameters(command=sys.executable, args=["-m", module], cwd=str(ROOT))


SERVERS = {"gmail": stdio("mailmate.gmail_server"), "canvas": stdio("mailmate.canvas_server")}

loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()
workers = {}  # (server, id of target) -> (queue, task)


async def worker(target, queue):
    # keeps one connection open and answers the calls one by one
    async with Client(target) as client:
        while True:
            tool, args, answer = await queue.get()
            try:
                answer.set_result(await client.call_tool(tool, args))
            except Exception as e:
                answer.set_exception(e)


async def send(server, tool, args):
    target = SERVERS[server]
    key = (server, id(target))
    if key not in workers or workers[key][1].done():
        # first call, or the server died: start (again)
        queue = asyncio.Queue()
        workers[key] = (queue, asyncio.create_task(worker(target, queue)))
    queue, task = workers[key]
    answer = loop.create_future()
    await queue.put((tool, args, answer))
    await asyncio.wait({answer, task}, return_when=asyncio.FIRST_COMPLETED)
    if answer.done():
        return answer.result()
    raise task.exception() or RuntimeError("server stopped")


def call(server, tool, args):
    try:
        result = asyncio.run_coroutine_threadsafe(send(server, tool, args), loop).result(CALL_TIMEOUT)
    except Exception as e:
        return {"error": f"{server} server is not available: {e}"}
    if result.is_error or not result.content:
        return {"error": f"{tool} failed"}
    return json.loads(result.content[0].text)
