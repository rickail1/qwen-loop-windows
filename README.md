# Qwen Loop Windows

[English](README.en.md) · [下载 Windows 安装包](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.1)

在 Jan 里运行本地 **Qwen4-35B-A3B**，可以用中文聊天、读 PDF 和图片，也可以按需启用 CloakBrowser 查网页。安装器会配置 Jan、Strata、DealignAI Q4_K_M 模型权重和 Loop。Jan 首次打开是空白对话，默认助手没有预设指令。

**本安装包只支持 Windows x64 和 NVIDIA 显卡。** 需要支持 CUDA 13 的 NVIDIA 驱动和 WebView2。这份安装包没有 AMD、Intel 显卡、纯 CPU、macOS 或 Linux 版本。

## 安装

1. 在 [Release](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.1) 下载 **Qwen-Loop-Windows-x64.zip** 并全部解压。页面附有 SHA-256 校验文件。
2. 双击 **Install.cmd**。ZIP 约 59 MiB，首次安装会从上游下载四十多 GB 的模型和依赖，还会在本机准备模型文件。安装盘请预留至少 **66 GiB**。下载中断时，重新运行同一个入口。
3. 安装完成后 Jan 会自动打开。看到 **Qwen 运行中** 就能聊天，以后双击 **Start-Jan.cmd**。想改上下文窗口或 KV 缓存精度时，打开 **Qwen Settings.cmd**。

## 能做什么

| 功能 | 用法 |
| --- | --- |
| 本地聊天 | 在 Jan 里直接对话、续问、改写或总结。装完即可离线使用，无需云端模型 API 密钥。 |
| PDF、图片和 OCR | 把附件拖进对话。可提取 PDF 已有的文字，也可用 PaddleOCR／PP-StructureV3 识别扫描页与混合页面。Qwen 能查看图片，DAVE 可对重复目标做计数估算。 |
| 长上下文 | 默认 **256K FP16 KV**。可分别选择 **64K–1M** 的窗口和 **FP16、INT8、FP8、K8V4、Q4_0** 缓存格式。调的是对话缓存，模型权重仍为 Q4_K_M。 |
| 可选网页检索 | CloakBrowser 可以搜索、打开网页、保留多个标签页并对照来源。该工具默认关闭，需要使用自己的 CloakBrowser 授权。 |

要启用联网，先在 **Qwen Settings.cmd** 设置 CloakBrowser 授权并测试连接，再在 **Jan → 设置 → MCP 服务** 打开 **Qwen CloakBrowser**。遇到网站登录或人机验证时，在原标签页手动完成。聊天推理和附件处理在本机运行，启用网页工具后，搜索词与请求会发往相应服务和网站。

## 实测机器和结果

以下是同一台 **Windows x64 · RTX 5080（16 GB 显存）· 32 GB 系统内存 · NVMe SSD** 上的验收和实验。

| 测试 | 设置 | 结果 |
| --- | --- | --- |
| 公开安装包 | **256K FP16 KV**，默认配置 | 全新安装目录内完成安装、本地首轮聊天、图片读取和 DAVE 计数。也验证了中文安装路径下的 PDF OCR，以及启用 CloakBrowser 后通过 Jan 读取两个公开网页。 |
| 本机长文实验 | **512K INT8 KV**，Jan 和浏览器同时打开 | 读入 **62,087 个 token** 时，测得最低可用物理内存约 **9.06 GiB**。 |
| 接近窗口上限的实验 | **512K INT8 KV** 候选配置 | 一次实际输入 **491,278 个 token** 的追问完成，**10 项检查通过 9 项**，错在剩余额度的计算。 |

这是一台实测机器的记录，显存相同的设备也可能因系统内存、驱动和磁盘而表现不同。**1M 是设置里提供的最高选项，目前没有本安装包的 1M 验收结果。** RTX 5080 16 GB + 32 GB 是已验证的配置，最低硬件要求仍待更多设备实测。

如果本机已有另一套 Strata 或其他应用占用 **8091**，先在该程序里停掉服务，再打开这套 Jan。

## 上游和许可

这是使用 [Jan](https://github.com/janhq/jan)、[Strata](https://github.com/Niko1221/Strata) 等上游项目的独立安装集成。组件来源、对应许可与下载方式见 [第三方说明](THIRD-PARTY-NOTICES.md)。Release 也提供安装脚本和适配源码快照。
