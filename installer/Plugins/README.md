# Qwen 本地插件维护入口

**从这里接手，无需先开 Jan。** [tool-catalog.json](tool-catalog.json) 统一登记本地工具、联网服务和 Qwen 核心运行时，记录入口、调用方、依赖、版本和验收办法。可选工具的启用状态保存在 `tool-state.json`。

**Strata 是核心运行时。** 程序在旁边的 `strata` 目录，由 Jan 的「启动 Qwen」「停止 Qwen」管理。停掉它会释放本机模型，Jan 仍可查看历史或使用其他提供商。PaddleOCR、PP-StructureV3、YOLOE 和 DAVE 负责可选的附件处理，通过清单管理各自的启用状态。

重新安装已卸载工具时，退出 Jan，再次运行本目录上一级的 `Install.cmd` 并勾选该工具。装回后可在管理器重新启用；Cloak 的会话开关在 Jan，安装器在补回已卸载的 Cloak 文件后会自动恢复其全局开关。

## 日常使用

双击 [Start-Plugin-Manager.cmd](Start-Plugin-Manager.cmd) 打开独立窗口。界面和命令的操作说明见 [Manager/README.md](Manager/README.md)。

主目录 [Start-Jan.cmd](../Start-Jan.cmd) 打开 Jan 并启动本机 Qwen。Strata 的后台入口在 `models/Start-Strata-Loop.cmd`，由 Jan 调用。

```powershell
& ".\Plugins\Manage-Plugins.ps1" List
& ".\Plugins\Manage-Plugins.ps1" Check
& ".\Plugins\Manage-Plugins.ps1" Show -Id dave
& ".\Plugins\Manage-Plugins.ps1" Disable -Id dave
& ".\Plugins\Manage-Plugins.ps1" Enable -Id dave
```

`Check -Id <工具ID>` 可以只查一项。检查只读，无需启动 Qwen。启停针对之后的附件任务，已开始的任务可以收尾。PP-StructureV3 依赖 PaddleOCR。禁用版面工具时 PDF 回退到纯文字 OCR；禁用 PaddleOCR 时两项图片 OCR 都暂停。

## 可选工具更新、替换、卸载

1. 用 `Show -Id` 看更新来源、依赖和验收方式。可禁用的工具先禁用。
2. 在临时目录验收新版，再替换原工具目录。如果脚本兼容原有输入输出，可以直接更新总配置中的 `worker.python` 和 `worker.script`。Strata 从总配置读取入口。保持相同路径更新时，无需改 Jan。
3. 跑 `Check -Id`，做一次条目中 `verify` 说明的真实样例验收，更新 `installedVersion` 后再启用。DAVE 与 YOLOE 共用 CPU PyTorch；PaddleOCR 和 PP-StructureV3 共用 Paddle 环境和识字权重。调整共享依赖前，两边都要测。
4. 卸载从独立窗口打开详情并预览，确认依赖和文件归属后退出 Jan，再执行。条目保留供重装，浏览器配置、聊天历史、原图和授权独立保留。

## 核心运行时更新与迁移

**升级 Strata。** 从 `Show -Id strata` 查更新来源和当前版本。把新版放进独立目录，用独立端口验收。引擎和控制层分开检查。切换前通过 Jan 的「停止 Qwen」退出当前服务。旧版本保留到切换验收通过，切换失败时将启动器和运行配置指回旧路径。

- **升级控制层时先检查 Jan 的原生连接。** 使用相同的 `/jan/v1` 基础路径，验证 `GET /jan/v1/models` 以及流式 `POST /jan/v1/chat/completions`。第二轮提交第一轮的完整历史，要求模型复述第一轮的随机标记。再验证图片输入和一次工具调用后续答，避免只检查首条消息。
- **原生路径缺失时优先移植两条路由。** [strata-jan-native.patch](strata-jan-native.patch) 以 Strata 官方控制层 0.2.29 为基础，把上述请求交给现有 OpenAI-compatible 处理器。可用 `git -C "<候选控制层目录>" apply --check "<补丁绝对路径>"` 预检，通过后去掉 `--check` 应用。若源码上下文已变，检查候选版本是否已包含相同能力；仍缺时，以补丁为参考移植缺少的路由，并沿用新版的权限检查。别把旧版整个 `server.py` 覆盖到新版。
- **上线前验收本地扩展。** 另测现有 Jan Responses 路径的旧会话续聊、图片工具与 PDF 附件、视觉加载与释放，以及所选模型的 Loop、上下文和 KV 配置。这些能力由当前控制层及运行配置提供，上面的两条路由补丁只覆盖原生连接。全部通过后切换，刷新总清单里的版本和文件路径，再跑 `Check -Id strata` 并用 Jan 复测。

**换用其他推理后端。** 按整套本机服务迁移。候选后端先独立启动，保留 Jan 聊天数据和当前 Strata 作为回退。除了上面的验收，还要确认模型和适配器能按预期加载、思考等级和上下文实际生效、附件和联网工具能回到对话、Jan 内手动停止及托盘退出能释放本机服务。Strata 的路由补丁只适用于 Strata。候选通过后再切换 Jan 的专用连接与服务管理入口。

### 上下文回退

退出 Jan 后运行根目录的 `Qwen Settings.cmd` 调整上下文或 KV，再用 `Start-Jan.cmd` 打开。核对前端预算和 `/health` 报告的实际窗口。
 
## 界面和日志

- 更新 Jan 时按 [Jan 升级验收优先级](../Jan/Jan-升级交接.md) 执行。插件管理使用本目录的独立窗口、配置和命令。旧 JanAdapter 打包流程已经退役。
- `QwenWeb` 存放本安装的 Node、浏览器适配和选装的 Cloak 组件。浏览器配置在 `QwenWeb/profile`。
- Strata 日志在 `strata/runtime`，Jan 适配日志在 `Jan/PdfBridge/session.log`，专用浏览器日志在 `Plugins/QwenWeb/browser-host.log`。
- 这份配置记录路径、接口和维护办法。授权、API 密钥与浏览器会话留在各自的存储里。


### Cloak 网页正文

Crawl4AI 0.9.6 位于 `Plugins/Crawl4AI`，仅解析 Cloak 已加载的 HTML。默认对照工具返回各来源的正文摘录和 `page_id`，可通过 `read_article` 选择章节或按 `next_offset` 继续。正文只在当前 MCP 进程内存中缓存。网页照常在 Qwen 专用 Cloak 保留可见标签页。

可用 `Manage-Plugins.ps1 Disable -Id crawl4ai` 暂停正文增强，再重开 Jan。此时对照仍走原有快照，Cloak 的搜索、打开网页和人工接管继续工作。
