# Qwen4 · Windows x64 / NVIDIA

全部解压到打算长期存放的位置。双击 Install.cmd，在第一页同时从 SC117 三档和 DealignAI 四档中选一档，并设置 KV 缓存、初始上下文和 Loop。第二页可选 PDF、OCR、图片理解、物体检测、计数和 CloakBrowser。全部跳过也能本地聊天。点击开始安装才会下载。下载中断后在原目录重开 Install.cmd。Jan 打开后等待“Qwen 运行中”即可发消息，以后双击 Start-Jan.cmd。

**本地绘图（可选）**

选装 Omni 后，在本地 Qwen 聊天框输入“帮我画一张蓝色茶壶的照片”。接着说“把上图的茶壶改成红色”，也可以上传一张图片说明修改要求。指令没有被识别时，用 `/draw` 加空格和描述，或点顶栏“绘图”。图片保存在 `Jan/Data/Omni`。绘图会暂停当前 Jan 管理的 Qwen，完成后恢复原来的运行状态，请等加载完成再聊天。

需要手动调参时，再选装 ComfyUI。先在聊天里问“KSampler 怎么用”，然后点顶栏 ComfyUI，打开工作流 Omni，修改提示词并点运行。结果保存在 `Plugins/Omni/ComfyUI-0.39.0/output`。保存工作流后回到 Jan 点“停止 ComfyUI”释放显存，关网页不会停止服务。

仅限非商业研究与评估。安装器从上游下载 [ChatR Labs Omni](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized) 及配套权重，遵循 [Qwen 研究许可](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE)。模型不附加内容过滤。建议 16 GB 显存、32 GB 内存，另留至少 30 GB 磁盘空间。

装好后双击 `Plugins/Start-Plugin-Manager.cmd` 管理插件。Jan 关闭时也能使用。

Open `Plugins/Start-Plugin-Manager.cmd` to manage installed tools, even with Jan closed.

换模型或添加功能可在退出 Jan 后重新运行安装器，已校验的模型保留。改上下文或缓存可用 Qwen Settings.cmd。Exa 搜索已集成在 Jan，CloakBrowser 需要自己的授权。可选的 Crawl4AI 整理 Cloak 已打开的网页，支持按章节续读。

Extract to a permanent folder and open Install.cmd. Choose one of three SC117 or four DealignAI models, then set the KV cache format, context window and optional Loop on the same page. Pick any additional features on page two and start the download. Select Crawl4AI to extract articles from pages opened in Cloak and read them by section. Cloak requires your own authorization. Use Start-Jan.cmd for future sessions.

DealignAI 首次安装时在本地将 GGUF 转成 Strata 可用的文件，需要额外的磁盘空间。已有对应 GGUF 可先放到解压目录的 models 文件夹，安装器会校验并复用。

Setup converts DealignAI GGUF weights locally and needs additional disk space. If you have the original GGUF, place it in the models folder before starting setup. Setup verifies and reuses it.

[DealignAI model page](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF) · [SC117 model page](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata)

第二页还可分别选装 Context7（公开开发文档）、Serena（本地项目符号和引用）、JADX（本地 APK 清单）。Crawl4AI 的长文可按目录标题或唯一章节号续读。

Page two also offers Context7 for public library docs, Serena for local code navigation and JADX for APK manifests. Crawl4AI can continue from a heading or unique section number in a long article.
