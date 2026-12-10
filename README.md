# Qwen Loop Windows

在 Windows 上用 Jan 运行本地 Qwen4-35B-A3B。安装包会下载固定版本的 Jan、Strata、DealignAI 权重和 Loop，并准备本机模型。打开 Jan 就可以聊天或添加图片、PDF。模型推理和附件处理在本机运行。

## 下载和安装

1. 到 [v0.1.0-preview.1 发布页](../../releases/tag/v0.1.0-preview.1) 下载 **Qwen-Loop-Windows-x64.zip**，并将 ZIP 全部解压。
2. 双击 **Install.cmd**。首次会下载约四十 GB 的模型和运行组件，完成后打开 Jan。
3. 以后双击 **Start-Jan.cmd**。通过 **Qwen Settings.cmd** 可以自选上下文长度和 KV 缓存格式。

需要 Windows x64、WebView2、支持 CUDA 13 的 NVIDIA 驱动，以及安装盘约 66 GiB 可用空间。下载中断可重新运行安装入口继续。若要验证下载完整性，可比对发布页附带的 SHA-256。

## 可选联网

在 **Qwen Settings.cmd** 中设定自己的 CloakBrowser 授权和测试浏览器，然后在 **Jan → 设置 → MCP 服务** 启用 **Qwen CloakBrowser**。联网工具默认关闭。浏览器通过 CloakHQ 的渠道安装，网页检索会访问目标网站。

本预览在 Windows 上验证了首次安装、本地聊天、含中文安装路径的 PDF OCR、图片处理和 CloakBrowser 多来源读取。1M 和各 KV 组合能在设置中选择，长上下文的实际可用性取决于本机。

## 上游和许可

这是从 [Jan](https://github.com/janhq/jan)、[Strata](https://github.com/Niko1221/Strata) 和其他上游项目整理的独立安装集成。依赖版本、来源、校验值和许可见安装包的 `setup` 目录及 [第三方说明](THIRD-PARTY-NOTICES.md)。
