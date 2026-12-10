# v1.3.0 · 两个模型作者，七个档位，独立插件管理器

**首次安装**请下载 `Qwen-Loop-Windows-v1.3.0-windows-x64.zip`（约 **56.7 MiB**），全部解压到长期存放的位置，双击 `Install.cmd`。默认配置另需下载约 **24.56 GB**。Jan 自动打开，看到「Qwen 运行中」即可聊天。

[升级到新版](README.md#升级到新版) · [迁移旧聊天](README.md#迁移旧聊天可选)

## 从 1.2.0 升级后有什么变化

| 改动 | 对使用者的影响 |
| --- | --- |
| **保留 SC117 三档，增加 DealignAI 四档** | 原有 Compact、Balanced、Ultra 继续可选。想用 GGUF 的用户可以选 IQ2_XXS、Q4_K_M、Q6_K 或 Q8_0。安装器会在本地完成转换。已有对应原始 GGUF，放入 `models` 后即可校验复用。 |
| **重新排版安装向导** | 两位作者各占一行，七个模型与缓存、上下文、Loop 可在同一屏比较。第二页按文件与图片、网页阅读和开发工具分组，左下角显示预计首次下载量。 |
| **插件管理移出 Jan 设置页** | 双击 `Plugins/Start-Plugin-Manager.cmd` 即可查看已装组件、版本、依赖和运行状态。退出 Jan 后也能管理。卸载会先预览影响范围，例如移除 Cloak 时停用依赖它的 Crawl4AI，保留 Crawl4AI 文件、浏览器资料和 Jan 共用的运行环境。 |
| **更新 Jan 的 Qwen 图标和 Exa 搜索行为** | Qwen 提供商使用专属图标。日常 Exa 检索默认做一次聚焦搜索，每次最多取三条结果；摘要不够时再补读网页。遇到额度限制时会提示模型结束本轮 Exa 检索。 |
| **区分模型启停与插件释放** | 整个模型仍在 Jan 顶栏启停。使用 DealignAI 独立视觉编码器时，可以在管理器中释放，下一次发图再加载。SC117 使用引擎内置视觉，可通过停止 Qwen 释放模型资源。 |

Context7、Serena、JADX 和 Crawl4AI 沿用 1.2.0 已有功能。维护者可以从插件清单和 Jan 升级交接文档找到各项功能的入口、检查方法和回退步骤。

**Windows x64 ZIP 的 SHA-256**

```text
863cf15d90a6845d3289f39daac2025b7caff13c2147c14a9efb8b6ffe13be26
```

## English

**v1.3.0 adds four DealignAI builds alongside the three SC117 builds and gives installed plugins their own manager.** Download `Qwen-Loop-Windows-v1.3.0-windows-x64.zip` (about **56.7 MiB**), extract it to a permanent folder and run `Install.cmd`. The default setup downloads about **24.56 GB** more. When Jan opens and shows **Qwen 运行中** (Qwen running), you can chat.

[Upgrade to the new version](README.en.md#upgrade-to-the-new-version) · [Move old chats](README.en.md#move-old-chats-optional)

| Change since 1.2.0 | What it means |
| --- | --- |
| **Seven model builds** | Keep SC117 Compact, Balanced or Ultra, or choose DealignAI IQ2_XXS, Q4_K_M, Q6_K or Q8_0. Setup converts the GGUF locally. It can verify and reuse an existing original GGUF placed in `models`. |
| **Redesigned wizard** | Both publishers, all seven models, KV cache, context length and Loop are visible on the first screen. The second groups document, image, web and developer tools. The download estimate updates with your choices. |
| **Standalone plugin manager** | Open `Plugins/Start-Plugin-Manager.cmd` to inspect versions, dependencies and runtime state, even when Jan is closed. Uninstall previews show the affected files and tools. Removing Cloak disables dependent Crawl4AI features and preserves the Crawl4AI files, browser profile and runtime shared with Jan. |
| **Qwen provider icon and Exa search** | Qwen has its own provider icon. For quick lookups, the policy calls for one focused Exa search with up to three results and a page fetch if the snippets leave a gap. Rate-limit messages ask the model to stop using Exa for that turn. |
| **Model and vision controls** | Jan’s top bar starts and stops the model. The manager can release a loaded DealignAI vision encoder until the next image request. SC117 uses in-engine vision and releases model resources when Qwen stops. |

Context7, Serena, JADX and Crawl4AI carry forward from 1.2.0. The plugin catalog and Jan upgrade guide document the entry points, checks and rollback procedure.
