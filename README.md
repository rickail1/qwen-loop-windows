# Qwen Loop Windows

**在 Windows 上用自己的显卡运行 Qwen4-35B-A3B。** 你选模型和需要的功能，安装器负责下载文件、配置推理引擎，再打开 Jan 聊天窗口。装好后，断网也能聊天、读 PDF、看图片。

[下载 Windows x64 安装包](https://github.com/rickail1/qwen-loop-windows/releases/download/v1.5.0/Qwen-Loop-Windows-v1.5.0-windows-x64.zip) · [v1.5.0 更新说明](RELEASE-v1.5.0.md) · [English](README.en.md)

- **电脑配置**　需要 Windows x64、NVIDIA 显卡、支持 CUDA 13 的驱动和 WebView2。

## 第一次安装

把 ZIP 完整解压到准备长期存放的文件夹，双击 **`Install.cmd`**。首次安装需要联网。

### 第一步　选择模型

| 模型来源 | 可选档位与文件大小 | 首次安装还要准备什么 |
| --- | --- | --- |
| [SC117](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) | Compact 11.49 GB · Balanced 22.64 GB · Ultra 28.08 GB | 另下载 11.52 GB 查找表，三个档位共用 |
| [DealignAI](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF) | IQ2_XXS 22.41 GB · Q4_K_M 37.45 GB · Q6_K 51.28 GB · Q8_0 59.42 GB | 文件已含查找表，本地转换还需要额外磁盘空间 |

已有上表中的 DealignAI 原始 GGUF 文件，可以先放进安装目录的 `models` 文件夹，校验通过后就能复用。

![模型设置页](setup-model-v1.5.0.png)

### 第二步　选择附加功能

![附加功能页](setup-tools-v1.5.0.png)

**联网操作** 网页搜索需要联网。Context7 会把库名和简短问题发给服务方。Serena 首次使用某种编程语言时可能需要下载语言服务器。

**本地绘图（可选）**

选装 Omni 后，在本地 Qwen 聊天框输入“帮我画一张蓝色茶壶的照片”。接着说“把上图的茶壶改成红色”，也可以上传一张图片说明修改要求。指令没有被识别时，用 `/draw` 加空格和描述，或点顶栏“绘图”。图片保存在 `Jan/Data/Omni`。绘图会暂停当前 Jan 管理的 Qwen，完成后恢复原来的运行状态，请等加载完成再聊天。

需要手动调参时，再选装 ComfyUI。先在聊天里问“KSampler 怎么用”，然后点顶栏 ComfyUI，打开工作流 Omni，修改提示词并点运行。结果保存在 `Plugins/Omni/ComfyUI-0.39.0/output`。保存工作流后回到 Jan 点“停止 ComfyUI”释放显存，关网页不会停止服务。

仅限非商业研究与评估。安装器从上游下载 [ChatR Labs Omni](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized) 及配套权重，遵循 [Qwen 研究许可](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE)。模型不附加内容过滤。建议 16 GB 显存、32 GB 内存，另留至少 30 GB 磁盘空间。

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
