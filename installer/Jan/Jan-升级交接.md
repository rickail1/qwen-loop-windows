# Jan 升级与前端定制交接

日常入口是 [Start-Jan.cmd](../Start-Jan.cmd)。此文件以当前 Jan **0.8.8** 为基线，记录前端定制的实现与验收。模型、插件和 Strata 维护见 [Plugins/README.md](../Plugins/README.md)。

## 升级前定位

- **程序与适配**分别在 `Jan/App` 和 `Jan/PdfBridge`。正常启动脚本先启动本地适配，再打开 Jan。直接运行 `Jan-Desktop.exe` 可用于区分原生能力和前端定制。
- **用户数据**在 `Jan/Data`。内含聊天、附件、提供商和 MCP 配置等用户数据。候选版本用独立应用目录和测试数据验证。升级前保留现用的程序、适配和数据快照，移交文档里不要抄入密钥、授权或聊天。
- **版本检查**见 [check-ui-build.cjs](PdfBridge/check-ui-build.cjs) 和 [jan-ui-build.json](PdfBridge/jan-ui-build.json)。程序或登记资源的 SHA-256 不匹配时，旧界面补丁会跳过，`PdfBridge/session.log` 会出现 `Jan UI adapter disabled`。下方检查只读，退出码 `0` 为匹配当前登记、`2` 为不匹配，传入候选 exe 路径可检查该程序。

```powershell
$root = (Get-Location).Path  # 在解压后的安装根目录执行
& "$root\Plugins\QwenWeb\runtime\node.exe" "$root\Jan\PdfBridge\check-ui-build.cjs"
& "$root\Plugins\Manage-Plugins.ps1" Check
```

## 必须先恢复

1. **Qwen 专用连接。** 提供商 ID 为 `qwen-local`，模型 ID 由所选档位生成，见 `setup/model-tier.txt` 和运行配置，基础地址为 `http://127.0.0.1:8091/jan/v1`。当前定制界面走该地址的 `/responses`。后端也提供原生 OpenAI-compatible `/chat/completions`，逐轮提交完整历史。新版可优先验收原生提供商。通用无状态 `/v1/responses` 曾导致 Jan 首轮成功、第二轮历史引用报错。专用适配只匹配本机提供商、模型和地址，其它提供商使用自己的连接。
2. **有效上下文。** 按当前安装选择核对 Strata 的 `/health.max_context`（默认 8192）和 KV 精度。Jan 需要按实际窗口和输出余量算预算。当前前端补丁读 `ctx_len`，缺失时读 `max_context_tokens`。

连接验收先在新聊天让模型记住随机码，再追问并复述。然后在已有对话追问一轮、上传一张测试图片、触发一次 MCP 调用，核对请求确实到了本机。

## 前端恢复表

优先测试新版的原生实现。需要移植时从候选构建提取相应资源，按下表的功能锚点重新适配。旧压缩文件名和替换字符串对应 0.8.8。实测通过后，再更新登记摘要。

| 功能 | 当前实现位置 | 验收 |
| --- | --- | --- |
| 聊天框联网与 MCP | Jan 原生 Web Search 和 MCP。配置在 `Jan/Data/settings.json` 和 `Jan/Data/mcp_config.json`。Exa 节流在 [qwen-provider.cjs](PdfBridge/qwen-provider.cjs) 的 `exaPolicy` 和传输层；Cloak 在 [safe_browser.py](../Plugins/QwenWeb/safe_browser.py)。 | 聊天框分别开启 Exa 和 Cloak，确认记录出现实际调用。Exa 日常新闻一次搜索、最多三条结果，必要时补读一页，限流后本轮停止。Cloak 深入检索对照多个来源，保留已开标签页。复用 Jan 原生开关。 |
| 四档思考，默认 XHigh | [qwen-provider.cjs](PdfBridge/qwen-provider.cjs) 放开本地 Qwen 的思考选择和请求传递，默认值在 `Jan/Data/settings.json`。 | 新聊天默认 XHigh。依次切低、中、高、极高，核对本机请求实际收到 `reasoning_effort` 的 `low`、`medium`、`high`、`xhigh`。验收后恢复默认。 |
| 展开思考及图片处理过程 | [qwen-provider.cjs](PdfBridge/qwen-provider.cjs) 的本机 Responses 传输，Strata 提供思考片段及图像工具处理记录。 | 展开一次回答确认实际思考文本可见。发一张带字图片，检查本轮处理记录与实际提取结果。另测原生视觉输入。 |
| 文件拖进聊天框 | [bridge.cjs](PdfBridge/bridge.cjs) 的附件入口和 `/import`，配合 [renderer.js](PdfBridge/renderer.js) 的 `__janCanDropDocument`、`__janDropDocument`。支持列表沿用该版 Jan 的 Documents & Code 文件选择器。 | 从资源管理器拖入 PDF、DOCX、TXT、MD 和 PNG，确认和「＋」选择支持的文件一致。实际发送一份文本文件和一张图片，核对读到的内容。 |
| PDF 自动路由和进度 | [bridge.cjs](PdfBridge/bridge.cjs) 的解析器接入、[renderer.js](PdfBridge/renderer.js) 的 `__janPdfParse` 和 [worker.py](PdfBridge/worker.py) 的逐页处理。 | 测普通文本 PDF、扫描或混合页、含表格的短 PDF。普通页优先用 Jan 原生提取，扫描与结构按需走本地 OCR 和版面识别。检查进度可见、内容可答，避免稀疏空格导致两页文件超预算。 |
| 顶栏启动／停止 Qwen | [qwen-provider.cjs](PdfBridge/qwen-provider.cjs) 标记本机模型选择器，[renderer.js](PdfBridge/renderer.js) 挂载按钮，[bridge.cjs](PdfBridge/bridge.cjs) 转给 [session.cjs](PdfBridge/session.cjs) 管理模型进程。 | 看历史时可保持 Qwen 停止。启动后显示加载和就绪，切换到其它 API 时 Qwen 继续运行。手动停止后 Jan 历史可继续看。从托盘退出时，确认本会话的 Qwen 和 Qwen 专用 Cloak 退出。 |
| 千问图标 | [qwen-provider.cjs](PdfBridge/qwen-provider.cjs) 的头像分支及 `PdfBridge/assets/qwen-local.png`。 | 检查模型选择器和设置中的提供商图标。装饰项，可最后决定是否移植。 |

## 切换与回退

1. 先在隔离候选环境验收连接与预算，再恢复仍缺失的前端行为。优先保留顶栏启停、四档思考、思考展开、PDF/图片进度、拖放和聊天框联网操作。
2. 验收通过后，将程序、适配脚本、候选原始资源和登记摘要配套切换。上线再做一轮两回合问答、一次附件和一次托盘退出。
3. 若新版回归，回退到配套的旧程序及适配。若新版迁移过日用数据格式，按升级前快照恢复对应格式。临时可用 `models/Start-Strata-Loop.cmd` 独立启动 Qwen，Jan 用本机 `/jan/v1` 的 OpenAI-compatible 方式连接。回到 Jan 托管前先停止独立实例，避免 8091 端口争用。

[插件管理](../Plugins/Start-Plugin-Manager.cmd) 已是独立窗口，支持启停、释放和卸载预览。旧 Jan 设置页的「本地工具」入口和旧 JanAdapter 打包流程已退役。
