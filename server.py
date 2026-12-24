"""A single business inbox. HTTP is loopback-only. No outbound requests."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import sqlite3
from uuid import UUID

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from starlette.responses import HTMLResponse, JSONResponse
from portal import render
from pydantic import BaseModel, ConfigDict, Field


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    description: str = Field(min_length=1)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1)
    about: str = Field(min_length=1)
    items: list[Item]


def digest(receipt: str) -> bytes:
    try:
        key = UUID(receipt)
        if key.version == 4 and str(key) == receipt:
            return hashlib.sha256(key.bytes).digest()
    except ValueError:
        pass
    raise ValueError("Use a private random UUIDv4, lowercase with hyphens")


def valid(text):
    if not text.strip() or len(text) > 4000:
        raise ValueError("Expected 1-4000 characters of nonblank text")
    return text.strip()


class Status(BaseModel):
    number: int
    received_utc: str
    status: str
    reply: str | None


class Inbox:
    def __init__(self, db, profile):
        self.db = db
        self.profile = Profile.model_validate_json(Path(profile).read_bytes())
        self.items = {i.id: i for i in self.profile.items}
        if len(self.items) != len(self.profile.items):
            raise ValueError("Duplicate catalog ID")
        with closing(sqlite3.connect(db)) as con, con:
            con.execute("CREATE TABLE IF NOT EXISTS owner (id INTEGER PRIMARY KEY, name TEXT)")
            con.execute("INSERT OR IGNORE INTO owner VALUES(1,?)", (self.profile.name,))
            if con.execute("SELECT name FROM owner WHERE id=1").fetchone()[0] != self.profile.name:
                raise ValueError("Use a separate database for each business")
            con.execute("""CREATE TABLE IF NOT EXISTS inquiry (
                id INTEGER PRIMARY KEY, token BLOB UNIQUE NOT NULL,
                item TEXT NOT NULL, question TEXT NOT NULL,
                created TEXT DEFAULT CURRENT_TIMESTAMP, reply TEXT)""")

    def submit(self, receipt, item_id, question):
        token, question = digest(receipt), valid(question)
        with closing(sqlite3.connect(self.db)) as con, con:
            con.execute("BEGIN IMMEDIATE")
            old = con.execute("SELECT item,question FROM inquiry WHERE token=?", (token,)).fetchone()
            if old:
                if old != (item_id, question):
                    raise ValueError("Receipt already used with a different request")
            else:
                if item_id not in self.items:
                    raise ValueError("Unknown item")
                con.execute("INSERT INTO inquiry(token,item,question) VALUES(?,?,?)",
                            (token, item_id, question))
        return self.status(receipt)

    def status(self, receipt):
        with closing(sqlite3.connect(self.db)) as con:
            row = con.execute("SELECT id,created,reply FROM inquiry WHERE token=?",
                              (digest(receipt),)).fetchone()
        if not row:
            raise ValueError("No matching receipt")
        return dict(number=row[0], received_utc=row[1],
                    status="answered" if row[2] else "received", reply=row[2])

    def respond(self, number, reply):
        with closing(sqlite3.connect(self.db)) as con, con:
            changed = con.execute("UPDATE inquiry SET reply=? WHERE id=? AND reply IS NULL",
                                  (valid(reply), number))
            if not changed.rowcount:
                raise ValueError("Unknown or already answered inquiry")

    def records(self):
        with closing(sqlite3.connect(self.db)) as con:
            con.row_factory = sqlite3.Row
            return [dict(r) for r in con.execute(
                "SELECT id,item,question,created,reply FROM inquiry ORDER BY id DESC")]


def build(inbox, port):
    app = FastMCP("AIMCP Business", host="127.0.0.1", port=port,
                  stateless_http=True, json_response=True)
    read = ToolAnnotations(readOnlyHint=True, destructiveHint=False)

    @app.custom_route("/", methods=["GET"])
    async def homepage(request):
        return HTMLResponse(render(inbox.profile.model_dump(), live=True))

    @app.custom_route("/catalog.json", methods=["GET"])
    async def public_catalog(request):
        return JSONResponse(inbox.profile.model_dump())

    @app.tool(annotations=read)
    def catalog() -> Profile:
        """Read this business's public profile, products and services."""
        return inbox.profile

    @app.tool(annotations=ToolAnnotations(readOnlyHint=False, destructiveHint=False,
                                          idempotentHint=True))
    def submit_inquiry(item_id: str, question: str, receipt: str) -> Status:
        """Send an authorized inquiry or RFQ, not an order. Save a new random
        UUIDv4 privately before sending. Reuse it only for exact retries."""
        return Status(**inbox.submit(receipt, item_id, question))

    @app.tool(annotations=read)
    def inquiry_status(receipt: str) -> Status:
        """Read the status and business reply using your private UUIDv4 receipt."""
        return Status(**inbox.status(receipt))

    return app


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", default=str(Path(__file__).with_name("example.json")))
    parser.add_argument("--db", default="inbox.sqlite")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("action", choices=["http", "stdio", "inbox", "reply"])
    parser.add_argument("--number", type=int)
    parser.add_argument("--text")
    args = parser.parse_args()
    box = Inbox(args.db, args.profile)
    if args.action == "inbox":
        for record in box.records():
            print(json.dumps(record, ensure_ascii=False))
    elif args.action == "reply":
        if not args.number or not args.text:
            parser.error("reply requires --number and --text")
        box.respond(args.number, args.text)
    else:
        build(box, args.port).run(transport="streamable-http" if args.action == "http" else "stdio")


if __name__ == "__main__":
    main()
