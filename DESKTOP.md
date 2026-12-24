# AIMCP 自助建站 · Windows x64 预览版

[下载已发布版本及 SHA256](https://github.com/yandie-AI/aimcp-business-server/releases)。本预览版没有代码签名，下载前核对来源，校验值必须使用对应构建发布的 SHA256.txt。如企业策略要求签名，请用源码或等签名版，不关闭安全防护。

1. 运行 AIMCP-Setup.exe 会在当前用户的 LocalAppData/AIMCP 安装并创建桌面快捷方式。程序只监听本机随机端口，浏览器打开操作页。关闭时点右上方退出工具。卸载时退出后移除快捷方式和安装目录，用户目录的 AIMCP-Studio 保留已导出的公开资料。
2. 选择 Codex + DeepSeek，填写自己的 DeepSeek API Key，描述企业。每次拟稿通过独立配置的 Codex CLI 直接调用 DeepSeek，密钥只用于本次会话，资料交给所选服务商处理。没有密钥可以手工填写；其他兼容 Chat Completions 的模型可直接拟站点草稿，不经过 Codex。没有购买模型、开通支付或代充。桌面渠道自动拟稿和交互式部署使用 DeepSeek。
3. 核对公开内容再生成，私密资料不要填入网页。每次导出到新目录。重新导入 catalog.json 可以继续编辑。生成的文件只含静态站，不能直接当作可以收发客户询价的远程 MCP 服务。
4. 有官网时可复用现有服务器。可在部署页开启独立 Codex 会话，或将生成的 ZIP 部署包交给有服务器权限的机器，解压后使用 $aimcp-deploy。需要服务器时由老板在腾讯云等官方渠道自行登录、确认费用和付款。只公开 public 下两份文件，勿上传工作目录。公网 MCP 应另行配置访问控制。正式切换先核实域名、证书、原站备份、授权和回滚方案。
5. 分别选择豆包、千问、ChatGPT、个人助手、客户或供应商。表单共用审批过的资料，单独填写渠道说明，可逐个导出。官方渠道入口与准备资料分离，平台要求可能变化，登录、资质和提交由企业办理。个人或合作方获得的是可安装的公开资料 Skill，不包含模型账户，也不会自动发送给任何人。渠道草稿在本次页面会话内保留，退出前导出。

## 开发验证

Python 3.10+ 本机运行 python studio.py 。浏览器回归使用 python check_studio.py，需 Playwright 和 Chromium。Windows 打包使用 Python 3.13、PyInstaller 6.22.3，执行 python package_windows.py。下载官方 npm 分发的 [Codex CLI 0.179.0](https://github.com/openai/codex/tree/rust-v0.179.0) 并核对 SHA512，保留 Apache 2.0 许可和 NOTICE。国内安装不要求预装 Python、Git、Codex 或登录 ChatGPT。源码构建仍需能下载依赖。使用者需要能访问其所选模型。详见 [DeepSeek 官方配置](https://api-docs.deepseek.com/quick_start/agent_integrations/codex/)。

## 隔离积分验证

trial_gateway.py 使用 AIMCP_API_KEY 和随机 AIMCP_TRIAL_TOKEN，在回环地址 18772 提供 /draft。客户端设置 AIMCP_STUDIO_GATEWAY 指向该地址后才能启用。仅用于测试。每个新测试凭证 5 个无现金价值的测试积分，生成一份企业草稿 1 分，异常回退，重复请求返回 409。余额及请求状态保存到 trial.sqlite，不记录草稿内容。进程异常终止可能留下 pending，需要人工对账。没有线上账户、充值、开票、退款或正式计费，不可用于收款。
