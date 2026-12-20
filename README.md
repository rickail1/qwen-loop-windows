# Qwen Loop Windows

**在 Windows 上用自己的显卡运行 Qwen4-35B-A3B。** 你选模型和需要的功能，安装器负责下载文件、配置推理引擎，再打开 Jan 聊天窗口。装好后，断网也能聊天、读 PDF、看图片。

[下载 Windows x64 安装包](https://github.com/rickail1/qwen-loop-windows/releases/download/v2.0.0/Qwen-Loop-Windows-v2.0.0-windows-x64.zip) · [v2.0.0 更新说明](RELEASE-v2.0.0.md) · [English](README.en.md)

- **电脑配置**　需要 Windows x64、NVIDIA 显卡、支持 CUDA 13 的驱动和 WebView2。

## 第一次安装

把 ZIP 完整解压到准备长期存放的文件夹，双击 **`Install.cmd`**。首次安装需要联网。

### 第一步　选择模型

| 模型来源 | 可选档位与文件大小 | 首次安装还要准备什么 |
| --- | --- | --- |
| [SC117](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) | Compact 11.49 GB · Balanced 22.64 GB · Ultra 28.08 GB | 另下载 11.52 GB 查找表，三个档位共用 |
| [DealignAI](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF) | IQ2_XXS 22.41 GB · Q4_K_M 37.45 GB · Q6_K 51.28 GB · Q8_0 59.42 GB | 文件已含查找表，本地转换还需要额外磁盘空间 |

已有上表中的 DealignAI 原始 GGUF 文件，可以先放进安装目录的 `models` 文件夹，校验通过后就能复用。

![模型设置页](setup-model-v2.0.0.png)

### 第二步　选择附加功能

![附加功能页](setup-tools-v2.0.0.png)

**联网操作** 网页搜索需要联网。Context7 会把库名和简短问题发给服务方。Serena 首次使用某种编程语言时可能需要下载语言服务器。

**漫画翻译（可选）**

选装漫画翻译会同时启用图片理解。先发一张日文或英文漫画，告诉 Qwen 想看嵌字试译。满意后，可一次发多页，或说“帮我把一整个文件夹的漫画汉化，按文件名顺序嵌回去”。Jan 请求授权时可以只允许一次，然后在系统窗口里选目录。请先解压压缩包。

- 直接发图按上传顺序处理。批量成品在 `Jan/Data/Manga` 下本次任务的 `图片_中文` 目录。同一聊天里只发新页并说明要接着上批翻，追加后请打开最新回复里的目录。
- 文件夹只处理第一层 PNG、JPEG、WebP 图片，按文件名中的数字排序。成品放在原目录旁的同名 `_中文` 目录。保留原件，遇到同名但内容不同的文件会报告冲突。
- 中断后用相同来源和顺序续译，文件夹任务请重新选择原目录。程序会核对已有成品。批次资料、原图快照和术语记录保存在本机，删除这些资料会影响续译。
- 可以另开聊天，推理请求重叠时可能排队。顶栏显示保存进度。批量嵌字优先使用本地中文分词来换行，缺少排版资源时使用普通换行。请对照原图检查人名、标题、小字和排版。术语核对只覆盖已记录的译名。

### 第三步　开始聊天

点 **「开始安装」**后，如果中途下载断开，重开 `Install.cmd` 可继续。

安装完成后，Jan 会自动打开。等待顶部显示 **「Qwen 运行中」**，就可以发消息了。

## 以后从哪里打开？

| 要做的事 | 打开的文件 |
| --- | --- |
| 日常启动 | `Start-Jan.cmd` |
| 改预留容量、换模型、开关 Loop 或补装插件 | 从系统托盘退出 Jan，再打开 `Install.cmd`，向导会记住上次的选择 |
| 调整上下文、KV 缓存或设置 Cloak 授权 | 从系统托盘退出 Jan，再打开 `Qwen Settings.cmd` |
| 查看、停用或卸载插件 | `Plugins/Start-Plugin-Manager.cmd`，Jan 关闭时也能用 |

[安装器源码](installer/) · [构建说明](BUILD.md) · [插件维护](installer/Plugins/README.md) · [第三方组件与许可](THIRD-PARTY-NOTICES.md)

由 rickail1 维护，使用 [OpenAI Codex](https://github.com/openai/codex) 辅助开发和测试。
