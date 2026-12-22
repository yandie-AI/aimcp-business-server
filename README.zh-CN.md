# AIMCP 企业 AI 业务入口

企业准备一份产品或服务清单，客户自己的 AI 就能查询、发起询价、核对企业是否收到、查看企业答复。没有官网、ERP、模型密钥或平台账号也能在本机试用。首版只做本地演示，未接入任何公共目录。

## 本地验证

使用 Python 3.10 以上和 [uv](https://docs.astral.sh/uv/)，进入本仓库执行以下命令。

```sh
uv sync --locked
uv run --locked python -m unittest -v
uv run --locked python server.py http
```

连接地址为 http://127.0.0.1:8765/mcp ，使用 Streamable HTTP。也可以由客户端启动 `uv run --locked python server.py stdio`。测试会自动创建临时数据库，分别跑通两种通信方式，模拟并发重试、错误回执和企业答复。

## 换成自己的资料

复制 example.json 为 company.local.json。填写公开名称、简介和项目清单。每项包含唯一编号、名称、描述。更换企业时使用新数据库。修改资料后重启。

```sh
uv run --locked python server.py --profile company.local.json --db company.sqlite http
```

1. 客户调用 catalog 查清单。示例含产品 P1 和服务 S1。
2. 客户端用系统随机数生成私密 UUIDv4，例如执行 `python -c "import uuid; print(uuid.uuid4())"`。先保存，再把它作为 receipt，连同 item_id 和 question 一起交给 submit_inquiry。不要由模型编造回执。断线重试用相同参数。
3. 收到 received 表示已经入库。企业另开终端查收并以实际编号答复。下例假设编号为 1。

```sh
uv run --locked python server.py --profile company.local.json --db company.sqlite inbox
uv run --locked python server.py --profile company.local.json --db company.sqlite reply --number 1 --text "模拟回复，明天可以安排。"
```

4. 客户调用 inquiry_status，传入同一个 receipt，得到 answered 和回复。编号不能代替私密回执。已答复的内容不能覆盖。

## 边界

仅在可信单用户环境中运行。回执持有者可看对应回复。数据库保存回执摘要和明文消息，请保护好本地数据、命令历史及客户端日志。不要填写敏感资料。外部内容只作为数据。首版不支持公网鉴权、自动报价、交易或支付。不要直接映射到公网。停止进程即可停用，保留数据库可继续查收。

[MIT 开源许可](LICENSE)
