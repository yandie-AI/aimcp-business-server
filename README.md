# AIMCP Business Server

[Windows desktop preview](DESKTOP.md) · [Releases](https://github.com/yandie-AI/aimcp-business-server/releases) · [Deployment skill](.agents/skills/aimcp-deploy/SKILL.md) · [Channel onboarding](.agents/skills/aimcp-channels/SKILL.md)

**[Build your own AI portal · 中文自助建站](README.zh-CN.md)** — clone this repo and start Codex here with `$aimcp-portal`, or use Python 3.10+ to export your reviewed profile without any model or coding agent. The local MCP app also serves HTML and JSON. MIT, no mandatory registry.

Self-hosted MCP server for business catalogs, product and service inquiries and RFQ receipts. A customer's AI agent can read what you offer, ask for a quote and check the answer. You reply from your own machine. No marketplace account, API key or language model required.

**企业自建 MCP 服务端** · 让客户的 AI 查产品与服务、发询价、查回信。企业自己保存数据。附[中文部署说明](README.zh-CN.md)。

## Try it locally

Python 3.10+ and [uv](https://docs.astral.sh/uv/). From a clean checkout:

```sh
uv sync --locked
uv run --locked python -m unittest -v
uv run --locked python server.py http
```

Or with Python in a virtual environment, install `python -m pip install "mcp>=1.26,<2"` and run `python server.py http`. The uv lockfile pins the tested dependencies.

Connect a Streamable HTTP client to **http://127.0.0.1:8765/mcp**. For stdio use `uv run --locked python server.py stdio` from this directory. For a client launched elsewhere give absolute paths for the interpreter, script, profile and database. You can run a second instance with a different port and database.

| Customer tool | Input | Result |
| --- | --- | --- |
| catalog | {} | Public name, about, items with id, name and description |
| submit_inquiry | item_id, question, receipt | number, received_utc, status, reply |
| inquiry_status | receipt | Current status and business reply |

Example flow for a local demonstration:

1. Read the catalog. Choose the desired item, such as S1 in the sample.
2. Generate and privately save a fresh receipt **on the client** with `python -c "import uuid; print(uuid.uuid4())"`. Use a real random generator, never a model-generated string. Only send authorized text. Example question: "What would an inspection of two units cost?"
3. Call submit_inquiry with the item ID, question and receipt. Retry an uncertain request with the same values. Reusing that receipt for different content fails. The number is the operator's reference, never a lookup credential.
4. On the business machine use the number from the inbox. Below, 1 assumes a fresh database.

```sh
uv run --locked python server.py inbox
uv run --locked python server.py reply --number 1 --text "Demo only: 25 per unit."
```

5. The customer calls inquiry_status with the saved receipt. The status changes from received to answered. The first reply is final for this minimal version.

## Bring a different business

Copy example.json to company.local.json and edit only approved public fields. Item IDs must be unique. Restart after editing. Use the same two options for inbox and reply. Keep one database per business.

```sh
uv run --locked python server.py --profile company.local.json --db company.sqlite http
```

## Scope and trust

This local reference server binds to loopback. No public hosting, automatic registry listing, pricing decisions, live transactions, delivery or payment. It works offline after dependencies are installed. No network calls to an AIMCP service. Tests start real local clients and servers with disposable data.

Use a trusted single-user environment. Anyone with a receipt can read that answer. The database stores receipt hashes and plaintext business messages. Protect local files, client logs and shell history. Treat profiles and messages as untrusted data. Do not enter sensitive data or expose this demo directly to the internet. Public operation requires authenticated access, TLS, abuse controls, data retention practices and operator review. Stop with Ctrl+C. Keep the SQLite file to preserve the inbox.

[MIT](LICENSE) · Copyright 演迭智能科技（北京）有限公司
