# Qwen4 · Windows x64 / NVIDIA

全部解压到打算长期存放的位置。双击 Install.cmd，在第一页同时从 SC117 三档和 DealignAI 四档中选一档，并设置 KV 缓存、初始上下文和 Loop。第二页可选 PDF、OCR、图片理解、物体检测、计数、漫画翻译、绘图和 CloakBrowser。全部跳过也能本地聊天。点击开始安装才会下载。下载中断后在原目录重开 Install.cmd。Jan 打开后等待“Qwen 运行中”即可发消息，以后双击 Start-Jan.cmd。

**漫画翻译（可选）**

选装漫画翻译会同时启用图片理解。先发一张日文或英文漫画，告诉 Qwen 想看嵌字试译。满意后，可一次发多页，或说“帮我把一整个文件夹的漫画汉化，按文件名顺序嵌回去”。Jan 请求授权时可以只允许一次，然后在系统窗口里选目录。请先解压压缩包。

- 直接发图按上传顺序处理。批量成品在 `Jan/Data/Manga` 下本次任务的 `图片_中文` 目录。同一聊天里只发新页并说明要接着上批翻，追加后请打开最新回复里的目录。
- 文件夹只处理第一层 PNG、JPEG、WebP 图片，按文件名中的数字排序。成品放在原目录旁的同名 `_中文` 目录。保留原件，遇到同名但内容不同的文件会报告冲突。
- 中断后用相同来源和顺序续译，文件夹任务请重新选择原目录。程序会核对已有成品。批次资料、原图快照和术语记录保存在本机，删除这些资料会影响续译。
- 可以另开聊天，推理请求重叠时可能排队。顶栏显示保存进度。批量嵌字优先使用本地中文分词来换行，缺少排版资源时使用普通换行。请对照原图检查人名、标题、小字和排版。术语核对只覆盖已记录的译名。

**本地绘图（可选）**

选装 Omni 后，在本地 Qwen 聊天框输入“帮我画一张蓝色茶壶的照片”。接着说“把上图的茶壶改成红色”，也可以上传一张图片说明修改要求。指令没有被识别时，用 `/draw` 加空格和描述，或点顶栏“绘图”。图片保存在 `Jan/Data/Omni`。绘图会暂停当前 Jan 管理的 Qwen，完成后恢复原来的运行状态，请等加载完成再聊天。

需要手动调参时，再选装 ComfyUI。先在聊天里问“KSampler 怎么用”，然后点顶栏 ComfyUI，打开工作流 Omni，修改提示词并点运行。结果保存在 `Plugins/Omni/ComfyUI-0.39.0/output`。保存工作流后回到 Jan 点“停止 ComfyUI”释放显存，关网页不会停止服务。

仅限非商业研究与评估。安装器从上游下载 [ChatR Labs Omni](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized) 及配套权重，遵循 [Qwen 研究许可](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE)。模型不附加内容过滤。建议 16 GB 显存、32 GB 内存，另留至少 30 GB 磁盘空间。

装好后双击 `Plugins/Start-Plugin-Manager.cmd` 管理插件。Jan 关闭时也能使用。

Open `Plugins/Start-Plugin-Manager.cmd` to manage installed tools, even with Jan closed.

换模型或添加功能可在退出 Jan 后重新运行安装器，已校验的模型保留。改上下文或缓存可用 Qwen Settings.cmd。Exa 搜索已集成在 Jan，CloakBrowser 需要自己的授权。可选的 Crawl4AI 整理 Cloak 已打开的网页，支持按章节续读。

**Optional manga translation**

Select manga translation to enable vision as well. Try one English or Japanese page first. For Simplified Chinese lettering, send several pages in order or ask Jan to open the folder picker. You can approve a single call. Extract archives first.

Uploaded batches go under `Jan/Data/Manga` in a per-job `图片_中文` folder. To append pages, send the new images in the same chat and ask to continue the batch. Use the latest output path. Folder jobs read top-level PNG, JPEG and WebP files in natural filename order and save to a sibling folder ending in `_中文`. Originals are preserved. Check any conflicts before renaming files.

To resume, keep the same input and order or select the same folder again. Jan keeps local snapshots and translation records for this purpose. Chat requests can queue during translation. Review titles, small print and layout even when all pages were saved.

Extract to a permanent folder and open Install.cmd. Choose one of three SC117 or four DealignAI models, then set the KV cache format, context window and optional Loop on the same page. Pick any additional features on page two and start the download. Select Crawl4AI to extract articles from pages opened in Cloak and read them by section. Cloak requires your own authorization. Use Start-Jan.cmd for future sessions.

DealignAI 首次安装时在本地将 GGUF 转成 Strata 可用的文件，需要额外的磁盘空间。已有对应 GGUF 可先放到解压目录的 models 文件夹，安装器会校验并复用。

Setup converts DealignAI GGUF weights locally and needs additional disk space. If you have the original GGUF, place it in the models folder before starting setup. Setup verifies and reuses it.

[DealignAI model page](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF) · [SC117 model page](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata)

第二页还可分别选装 Context7（公开开发文档）、Serena（本地项目符号和引用）、JADX（本地 APK 清单）。Crawl4AI 的长文可按目录标题或唯一章节号续读。

Page two also offers Context7 for public library docs, Serena for local code navigation and JADX for APK manifests. Crawl4AI can continue from a heading or unique section number in a long article.
