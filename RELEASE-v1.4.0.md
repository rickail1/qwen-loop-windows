# Qwen Loop Windows v1.4.0｜按模型匹配推理引擎，更新文档、识图和浏览器组件

本版重新整理了安装器和构建流程。

## 下载与安装

下载 **`Qwen-Loop-Windows-v1.4.0-windows-x64.zip`**，约 57 MiB。模型和选装组件会在首次安装时另行下载。

需要 Windows x64、NVIDIA 显卡、支持 CUDA 13 的驱动和 WebView2。

1. 双击 `Install.cmd`。
2. 安装完成后 Jan 会自动打开。之后双击 `Start-Jan.cmd` 启动。

**已安装旧版的用户请全新安装。** 请先自行备份需要保留的资料，退出并卸载旧版，再安装本版。请勿覆盖旧目录。安装器不会自动迁移聊天记录、设置或授权。

## 本版变化

- **模型和引擎按系列配套。** DealignAI 使用 Strata 0.2.34，控制层和推理引擎均为 0.1.84。SC117 继续使用原有的 Strata 0.2.29 组合，保留 Compact、Balanced 和 Ultra 三档。
- **更新文档和图片工具。** PaddleOCR 与 PaddleX 更新至 3.8.0，继续使用 PP-OCRv6 Medium 和 PP-StructureV3。YOLOE 使用的 Ultralytics 更新至 8.4.246。
- **更新浏览器和运行组件。** Node.js 更新至 24.24.0 LTS，CloakBrowser 更新至 0.8.1，配套 Chromium 159 和 Python Playwright 1.65.3。CloakBrowser 需要自己的有效授权，可在 `Qwen Settings.cmd` 中设置。
- **更新 APK 解析工具。** JADX Headless MCP 更新至 0.8.2，保留现有工具接口。

## 开发与校验

构建工具会按固定版本和文件哈希准备组件，检查安装包内容，并根据改动选择回归测试。维护源码包为 `Qwen-Loop-Windows-v1.4.0-installer-source.zip`，两个压缩包的校验值见 `SHA256SUMS.txt`。
