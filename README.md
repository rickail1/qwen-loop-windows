# Qwen Loop Windows

[English](README.en.md) · [下载 Windows 安装包](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.2)

在自己的电脑上用 Qwen 聊天、读 PDF 和图片。双击安装，等 Jan 打开后就能发第一条消息。联网查资料可以之后再开启。

**适用电脑：Windows x64 + NVIDIA 显卡。** 需要 WebView2 和支持 CUDA 13 的 NVIDIA 驱动。**实测配置：RTX 5080（16 GB 显存）+ 32 GB 系统内存**，最低配置尚未验证。

**下载量和空间：安装 ZIP 约 59 MiB，首次还会下载四十多 GB，安装盘至少留出 66 GiB。**

## 第一次安装

1. 下载 [**Qwen-Loop-Windows-x64-preview.2.zip**](https://github.com/rickail1/qwen-loop-windows/releases/download/v0.1.0-preview.2/Qwen-Loop-Windows-x64-preview.2.zip)，**全部解压到打算长期存放的位置**。安装会记住这个位置，装好后请保留目录结构。
2. 双击 **Install.cmd**。让安装窗口保持打开，等待它下载、校验依赖和准备模型。下载中断时，重新双击同一个文件就能继续。
3. Jan 会自动打开。看到 **Qwen 运行中** 就能发第一条消息，窗口里留有空白对话供你输入。以后启动时双击 **Start-Jan.cmd**。

![Jan 已就绪，空白聊天框可以直接输入。](jan-ready.png)

## 这套工具怎么分工

**Jan** 是你看到的聊天窗口，**Qwen** 是回答你的模型，**Strata** 负责在本机运行模型，**Loop** 已经配好。你可以直接聊天，也可以把 PDF 或图片拖进对话。扫描件会自动用 **OCR** 提取文字。第一次用，保持默认设置即可。

安装完成后，本地聊天和附件处理可以离线使用。**CloakBrowser** 是可选的网页检索工具。要联网查资料，先打开 **Qwen Settings.cmd**，填自己的授权，测试连接，勾选启用并保存。也可以在 Jan 的 **设置 → MCP 服务** 启用。启用后可打开网页并对照多个来源，搜索词和网页请求会发往相应的服务和网站。

## 用熟之后再调

**上下文**是模型一轮能同时参考的内容量，包含聊天记录、附件里的文字和工具读回来的网页。窗口越大，通常需要越多内存。**KV 缓存精度**影响这部分缓存的内存占用。公开包默认 **256K FP16 KV**，开箱流程已验收。改变这两个设置时，模型权重仍是 **Q4_K_M**。

要修改时，从 Windows 托盘**完全退出 Jan**，双击 **Qwen Settings.cmd**，选择窗口和 KV 精度，保存后用 **Start-Jan.cmd** 重新打开。可选窗口为 64K 至 1M，缓存格式包括 FP16、INT8、FP8、K8V4 和 Q4_0。**1M 是可选上限，尚未验收。**

在同一台 **RTX 5080 16 GB + 32 GB RAM** 的机器上，我们用 **512K INT8 KV** 完成过一次实际读入 **491,278 个 token** 的追问，10 项检查通过 9 项，错在剩余额度的计算。该次实验还用了 **3 GiB 显存预留、非缓冲模型读取，以及初始 24 GiB、上限 48 GiB 的 Windows 页面文件**。这些是实验条件。在公开包里只选 512K + INT8，不能复现完整的设置。

## 版本与上游

下载页附 SHA-256 校验值和安装源码快照。组件来源和许可见 [第三方说明](THIRD-PARTY-NOTICES.md)。如果同一台电脑上有另一套 Strata 或其他服务占着本机 **8091** 端口，先从那个程序停止服务，再打开这份 Jan。
