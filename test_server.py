"""Run with python -m unittest -v. Only uses temporary databases and loopback."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from uuid import uuid4

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

from server import Inbox

ROOT = Path(__file__).resolve().parent


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "test.sqlite"
        self.box = Inbox(self.path, ROOT / "example.json")
        self.key = str(uuid4())

    def test_simultaneous_retries(self):
        with ThreadPoolExecutor(8) as pool:
            ids = list(pool.map(lambda _: self.box.submit(self.key, "S1", "When?")["number"], range(16)))
        self.assertEqual(set(ids), {1})
        self.assertEqual(len(self.box.records()), 1)
        with self.assertRaises(ValueError):
            self.box.submit(self.key, "P1", "When?")

    def test_reject(self):
        for values in [(self.key, "X", "Hello"), ("1", "P1", "?"), (self.key, "S1", " ")]:
            with self.assertRaises(ValueError):
                self.box.submit(*values)
        self.assertFalse(self.box.records())

    async def exchange(self, streams):
        async with ClientSession(*streams[:2]) as client:
            await client.initialize()
            tools = (await client.list_tools()).tools
            self.assertEqual({t.name for t in tools}, {"catalog", "submit_inquiry", "inquiry_status"})
            profile = (await client.call_tool("catalog", {})).structuredContent
            item = profile["items"][0]["id"]
            args = dict(receipt=self.key, question="Price for 2?", item_id=item)
            for _ in range(2):
                row = (await client.call_tool("submit_inquiry", args)).structuredContent
                self.assertEqual(row["status"], "received")
            self.assertEqual(len(self.box.records()), 1)
            self.assertTrue((await client.call_tool("inquiry_status", {"receipt": str(uuid4())})).isError)
            subprocess.run([sys.executable, str(ROOT / "server.py"), "--db", str(self.path),
                            "reply", "--number", str(row["number"]), "--text", "Example answer"], check=True)
            with self.assertRaises(ValueError):
                self.box.respond(row["number"], "overwrite")
            result = await client.call_tool("inquiry_status", {"receipt": self.key})
            self.assertEqual(result.structuredContent["reply"], "Example answer")

    def test_stdio(self):
        async def run():
            params = StdioServerParameters(command=sys.executable,
                args=[str(ROOT / "server.py"), "--db", str(self.path), "stdio"])
            async with stdio_client(params) as streams:
                await self.exchange(streams)
        asyncio.run(run())

    def test_http(self):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        proc = subprocess.Popen([sys.executable, str(ROOT / "server.py"), "--db", str(self.path),
                                 "--port", str(port), "http"])
        try:
            for _ in range(200):
                self.assertIsNone(proc.poll())
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=.1):
                        break
                except OSError:
                    time.sleep(.05)
            async def run():
                async with streamable_http_client(f"http://127.0.0.1:{port}/mcp") as streams:
                    await self.exchange(streams)
            asyncio.run(run())
        finally:
            proc.terminate()
            proc.wait(timeout=10)
