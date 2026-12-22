# Qwen Loop Windows

**Run Qwen4-35B-A3B on your own GPU in Windows.** Choose a model and the tools you want. The installer downloads the files, sets up the inference engine, and opens Jan so you can start chatting. Once setup is complete, you can chat offline and use the optional tools to read PDFs and ask questions about images.

[Download for Windows x64](https://github.com/rickail1/qwen-loop-windows/releases/download/v2.3.1/Qwen-Loop-Windows-v2.3.1-windows-x64.zip) · [What’s new in v2.3.1](RELEASE-v2.3.1.en.md) · [简体中文](README.md)

**System requirements** — 64-bit Windows (x64), an NVIDIA GPU with a driver that supports CUDA 13, and WebView2.

## First-time setup

Extract the entire ZIP file to the folder where you want to keep Qwen Loop. Double-click **`Install.cmd`**. You’ll need an internet connection for setup.

### 1. Choose a model

| Model family | Available builds and file sizes | What else you’ll need |
| --- | --- | --- |
| [SC117](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) | Compact 11.49 GB · Balanced 22.64 GB · Ultra 28.08 GB | All three builds share an 11.52 GB lookup table. The installer downloads it once. |
| [DealignAI](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF) | IQ2_XXS 22.41 GB · Q4_K_M 37.45 GB · Q6_K 51.28 GB · Q8_0 59.42 GB | The GGUF file includes the lookup table. You’ll need extra disk space to convert the model locally. |

Already have one of the original DealignAI GGUF files listed above? Put it in the `models` folder inside your installation directory. The installer will verify the file and reuse it if it matches.

![Model settings in the setup wizard](setup-model-v2.0.0.png)

### 2. Pick your add-ons

![Optional tools in the setup wizard](setup-tools-v2.0.0.png)

**What goes online?** Web searches need an internet connection. Context7 sends the library name and a short question to its service. The first time you use Serena with a programming language, it may need to download a language server.

**Optional manga translation**

Select manga translation to enable vision as well. Try one English or Japanese page first. For Simplified Chinese lettering, send several pages in order or ask Jan to open the folder picker. You can approve a single call. Extract archives first.

Uploaded batches go under `Jan/Data/Manga` in a per-job `图片_中文` folder. To append pages, send the new images in the same chat and ask to continue the batch. Use the latest output path. Folder jobs read top-level PNG, JPEG and WebP files in natural filename order and save to a sibling folder ending in `_中文`. Originals are preserved. Check any conflicts before renaming files.

After stopping, ask to preview a saved page from the latest batch in that chat. To resume, keep the same inputs in order. Qwen can reuse a folder path still in the chat context after you approve it. If you used the folder picker, select the folder again. Jan keeps local snapshots and translation records for this purpose. Chat requests can queue during translation. Batch lettering uses local Chinese word segmentation when available and falls back to standard wrapping. Check names, titles, small print and layout against the originals. The glossary check only covers recorded terms.

### 3. Start chatting

Click **开始安装** (Start installation). If a download stops partway through, run `Install.cmd` again to resume it.

Jan opens automatically when setup finishes. Once you see **Qwen 运行中** (Qwen is running) at the top of the window, you can send your first message.

## Which file should I open next time?

| I want to… | What to open |
| --- | --- |
| Start Qwen Loop | Double-click `Start-Jan.cmd`. |
| Change how much GPU or system memory to leave free, switch models, turn Loop on or off, or install more tools | Quit Jan from the system tray, then run `Install.cmd`. The wizard remembers your last selections. |
| Change the context length or KV cache settings, or set up my Cloak license | Quit Jan from the system tray, then run `Qwen Settings.cmd`. |
| View, disable, or uninstall plugins | Run `Plugins/Start-Plugin-Manager.cmd`. It works even when Jan is closed. |

[Installer source](installer/) · [Build instructions](BUILD.md) · [Plugin maintenance](installer/Plugins/README.md) · [Third-party notices and licenses](THIRD-PARTY-NOTICES.md)

Maintained by rickail1 with help from [OpenAI Codex](https://github.com/openai/codex) for development and testing.
