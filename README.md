# Qwen Loop Windows

[English](README.en.md) · **[下载 Windows x64 安装包](https://github.com/rickail1/qwen-loop-windows/releases/download/v1.0.0/Qwen-Loop-Windows-v1.0.0-windows-x64.zip)** · [v1.0.0 正式版说明与校验值](https://github.com/rickail1/qwen-loop-windows/releases/tag/v1.0.0)

在自己的 Windows 电脑上和 Qwen 聊天。安装器会准备模型和本地运行环境，完成后自动打开 Jan。装上对应的附加功能，还可以把 PDF 或图片拖进对话，让 Qwen 读扫描件、看图或标注物体。

| 下载前先看 | v1.0.0 |
| --- | --- |
| 适用电脑 | Windows x64、NVIDIA 显卡、支持 CUDA 13 的驱动和 WebView2。实测为 **台式机：Ryzen 7 9800X3D、RTX 5080 16 GB、32 GB DDR5**。最低配置仍待验证。 |
| 下载量 | 安装 ZIP **56.6 MiB**。首次安装另需下载，Compact 默认选项约 **24.56 GB**，Compact 全选约 **28.98 GB**。向导会随选择更新估算。 |
| 磁盘 | 请把 ZIP 解压到空间充足的本地磁盘。下载文件、解压和依赖缓存都要占空间。实用预留量可按向导下载估算再加 **15–20 GB**，这是规划余量，具体峰值取决于所选组件。 |

## 第一次安装

1. 下载上方的 **Windows x64 安装包**，全部解压到打算长期存放的文件夹。安装器会记录这里的路径。
2. 双击 **`Install.cmd`**。第一页同时选模型档位、KV 缓存、上下文和 Loop。不确定可以保留默认值 **Compact、INT8、8K、开启 Loop**，也可以把这一页截图连同显卡型号、显存和系统内存发给常用的 AI 一起判断。

   ![安装向导第一页，可同时看到三个模型、五种缓存格式、上下文长度和 Loop 开关。](setup-options.png)

3. 点 **下一步**。第二页按需勾选附件和网页功能。默认勾选 PDF 文本读取，全部跳过也能本地聊天。点 **开始安装**，保持窗口打开，等它下载、校验、准备模型。下载中断就在同一目录重开 `Install.cmd`，保留已下载的文件。

   ![安装向导第二页，可勾选 PDF、OCR、图片理解、物体检测、计数和浏览器接入。](setup-addons.png)

4. Jan 自动打开后，等到 **「Qwen 运行中」**，在空白输入框里发第一条消息。以后双击 **`Start-Jan.cmd`**。要补装插件，先从系统托盘完全退出 Jan，再运行同一份 `Install.cmd`；安装器会复用校验通过的模型文件。

   ![Jan 就绪后的空白聊天窗口，顶部显示绿色的「Qwen 运行中」。](jan-ready.png)

   图中是预览版的 Jan 窗口。正式版顶部会显示你选择的 SC117 档位和上下文；看到绿色的「Qwen 运行中」就可以输入。

## 为什么安装器一起安装 Jan 和 Strata

你在 **Jan** 里打字、拖入附件、看回复。点发送后，Jan 把问题交给本机的 **Strata**。Strata 加载你选的 **Qwen** 模型，调用显卡和系统内存完成计算，把生成的文字逐段送回 Jan。以后打开 `Start-Jan.cmd`，这两个程序会一起启动。

向导让你选模型、缓存和插件，因为这些会改变下载量、内存占用或你能做的事。聊天窗口和运行引擎则由安装器统一配好。换其中一个，就要重新适配和测试连续对话、附件传递、上下文设置和退出重开。目前项目集中维护 Jan + Strata 这一套，让初次安装的人打开窗口就能聊。[Jan 项目](https://github.com/janhq/jan) · [Strata 项目](https://github.com/Niko1221/Strata)

## 为什么正式版换成 SC117 三档

预览版在一台 RTX 5080 台式机上用 DealignAI 的 Q4_K_M（GGUF 格式）验证了长上下文聊天。正式版面向更多配置，选用 SC117 对同一 Qwen4-35B-A3B 基座做的三个无审查 Strata 原生包。三档沿用同一套去限制处理，主要区别是专家权重的压缩程度。Compact 压缩最多，Ultra 保留的精度最高。我们尚未在相同条件下对这三档和旧版进行回答质量横评。

| 档位 | SC117 建议显存 | 此档权重 | 含共用查找表的文件大小 |
| --- | ---: | ---: | ---: |
| Compact | **12 GB** | 11.49 GB | 约 23.01 GB |
| Balanced | **24 GB** | 22.64 GB | 约 34.16 GB |
| Ultra | **32 GB** | 28.08 GB | 约 39.60 GB |

**6 GB 显存能试吗？** Strata 上游给三档基础包标出的启动下限都是 **6 GB 显存**。6 GB 显卡想尝试可以从 Compact、8K 上下文开始。本项目目前验收的是 **16 GB 显存 + 32 GB 系统内存**的 Compact 配置，6 GB 笔记本的速度和稳定性仍待实测。[Strata 硬件说明](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata)

**系统内存另算。** 三档共用的 **11.52 GB** Q4 查找表放在系统内存里。SC117 将这份表列给 **16–32 GB 系统内存**的机器；这个范围只用于选择查找表。安装时只下载所选的一档权重和一份查找表。[SC117 三档模型与查找表说明](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata)

## 安装选项怎么选

**Loop** 会重复部分推理计算，复杂问题可能受益，生成可能慢一些，额外下载约 147 MB。向导默认开启。装了图片理解时，带图请求自动使用引擎支持的单次推理。

**上下文**是一次回答能参考多少聊天记录、附件和网页内容。**KV 缓存**用来保存这些内容的计算结果，格式会影响内存占用。向导提供 8K 到 1M 和 INT8、FP16、FP8、K8V4、Q4_0。默认从 8K INT8 起步，可以把更多内存留给模型。**1M 仅为可选值，本版未验收**。以后从托盘完全退出 Jan，打开 `Qwen Settings.cmd` 修改上下文或缓存，保存后重新启动即可复用同一档权重。换模型档位则需要运行安装器下载对应权重。

| 第二页的选项 | 装好后能做什么 |
| --- | --- |
| PDF 文本读取 | 把带文字层的 PDF 拖进对话，询问其中的内容。 |
| 扫描件 OCR 和版面识别 | 用 PaddleOCR 从扫描页和表格提取内容。选择后会同时安装 PDF 文本读取。 |
| Qwen 图片理解 | 直接问图片里有什么。 |
| YOLOE 物体检测 | 按类别定位物体，查看标注图。 |
| DAVE 重复物体计数 | 为相似物体生成候选框和编号，适合对照标注图复核。会一并安装 YOLOE 的运行环境。 |
| CloakBrowser | Jan 自带的 Exa 已能搜索，本次未填写个人搜索密钥。需要打开具体网页、对照多个来源时才考虑 CloakBrowser。它需要自己的授权，可在 `Qwen Settings.cmd` 中配置、测试并启用。 |

## 正式版验收范围

<details>
<summary>展开实测台式机的完整配置</summary>

| 部件 | 实测配置 |
| --- | --- |
| 系统 | Windows 11 专业工作站版 x64 |
| 处理器 | AMD Ryzen 7 9800X3D |
| 显卡 | ZOTAC GAMING GeForce RTX 5080 SOLID CORE 16 GB（桌面版，非 OC） |
| 系统内存 | BIWIN Black Opal DW100，2 × 16 GB，DDR5-6000 CL30 |
| 主板 | MSI MPG B850M EDGE TI MAX WIFI |
| 固态硬盘 | BIWIN X570 4 TB × 2（PCIe 5.0）+ Lexar NQ790 1 TB × 2（PCIe 4.0） |
| 散热 | Cooler Master Hyper 612 APEX PRO；Phanteks T30 机箱风扇 × 4 |
| 电源 | XPG KYBER 850W Gold |
| 机箱 | MSI MAG FORGE 321R AIRFLOW |

</details>

在上述 RTX 5080 台式机上，从最终 ZIP 解压到新目录，经 `Install.cmd` 安装 Compact、8K、INT8 和 Loop，并选装全部附加功能。为节省流量复用了原始下载，安装器重新校验，自动生成分词器并启动 Jan 和 Strata。首次聊天、同一对话连续追问、拖入 PDF、退出后重开并接着追问均通过。

同一配置还验证了混合扫描 PDF、原生读图、YOLOE 和 DAVE 聊天标注图，以及 Exa 搜索。CloakBrowser 已验证 Jan 能连接插件并返回缺少授权的提示，本轮跳过了授权后的网页访问。Balanced、Ultra、其他显卡和其余上下文组合仍待实测。

旧版用户可保留原目录，将正式版解压到**新目录**。两套使用同一个本机端口 8091，切换前请完全退出正在运行的那套。 [旧预览版](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.2) · [安装源码](installer/) · [构建说明](BUILD.md) · [第三方组件与许可](THIRD-PARTY-NOTICES.md)
