# Qwen Loop Windows

**在 Windows 上用自己的显卡运行 Qwen4-35B-A3B。** 你选模型和需要的功能，安装器负责下载文件、配置推理引擎，再打开 Jan 聊天窗口。装好后，断网也能聊天、读 PDF、看图片。

[下载 Windows x64 安装包](https://github.com/rickail1/qwen-loop-windows/releases/download/v2.3.2/Qwen-Loop-Windows-v2.3.2-windows-x64.zip) · [v2.3.2 更新说明](RELEASE-v2.3.2.md) · [English](README.en.md)

- **电脑配置**　需要 Windows x64、NVIDIA 显卡、支持 CUDA 13 的驱动和 WebView2。

## 第一次安装

把 ZIP 完整解压到准备长期存放的文件夹，双击 **`Install.cmd`**。首次安装需要联网。

### 第一步　选择模型

![模型设置页](setup-model-v2.0.0.png)

### 第二步　选择附加功能

![附加功能页](setup-tools-v2.0.0.png)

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
