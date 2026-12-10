# Qwen Loop Windows

[简体中文](README.md) · **[Download the Windows x64 installer](https://github.com/rickail1/qwen-loop-windows/releases/download/v1.2.0/Qwen-Loop-Windows-v1.2.0-windows-x64.zip)** · [v1.2.0 release notes and checksums](https://github.com/rickail1/qwen-loop-windows/releases/tag/v1.2.0)

Chat with Qwen on your Windows PC. With the optional tools, drop a PDF or image into chat to read scanned pages, ask about a picture or label objects.

Setup needs an internet connection. After that, chat and local attachments work offline. Web searches send your search terms to the search provider.

| Before you download | v1.2.0 |
| --- | --- |
| Requirements | Windows x64, an NVIDIA GPU, a CUDA 13–compatible driver and WebView2. |
| Downloads | **56.6 MiB** ZIP, plus about **24.56 GB** for Compact with defaults or **29.22 GB** for Compact with all add-ons. |
| Disk space | Allow **15–20 GB** beyond the wizard’s download estimate. Peak usage depends on the components you select. |

## First installation

1. Download the **Windows x64 installer** and extract the entire ZIP where you plan to keep it. Setup saves this path.
2. Double-click **`Install.cmd`**. Choose a model tier, KV cache, context size and Loop setting. For help, send an AI assistant a screenshot along with your GPU model, VRAM and system RAM.

   ![First setup screen with model, cache, context and Loop options.](setup-options.png)

3. Click **下一步 (Next)** to choose add-ons. PDF text reading is selected by default. Local chat works even if you skip them all. For multi-source comparisons or long articles, select Crawl4AI. This also selects CloakBrowser, which requires your own authorization. Three independent options add public library docs (Context7), local code navigation (Serena) and APK manifest inspection (JADX). Click **开始安装 (Install)** and keep the window open. If the download stops, keep the downloaded files and rerun `Install.cmd` in the same folder.

   ![Second setup screen with PDF, OCR, image, detection, counting, browser and developer tools.](setup-addons.png)

4. Jan opens automatically. When you see **Qwen 运行中 (Qwen running)**, send your first message. Next time, double-click **`Start-Jan.cmd`**. To add features later, quit Jan from the system tray and rerun the same `Install.cmd`. Setup reuses verified model files.

   ![Jan opens at an empty conversation with a green Qwen running indicator.](jan-ready-v1.0.0.png)

## Why Jan and Strata are installed together

**Jan** is where you type, drop files and read replies. **Strata** runs your chosen **Qwen** model locally and sends the reply to Jan.

Switching either program would require adapting and testing follow-up messages, attachments, context settings and relaunch. [Jan](https://github.com/janhq/jan) · [Strata](https://github.com/Niko1221/Strata)

## Why the stable release offers three SC117 builds

The preview used DealignAI Q4_K_M for long-context chat. SC117’s three native packs share the Qwen4-35B-A3B base and abliteration method. Pick a compression level that fits your VRAM and disk space.

| Tier | SC117 recommended VRAM | Minimum VRAM (upstream startup floor) | Tier weights | Files including shared table | Avg. bits per expert weight |
| --- | ---: | ---: | ---: | ---: | ---: |
| Compact | **12 GB** | 6 GB | 11.49 GB | ~23.01 GB | 2.13 |
| Balanced | **24 GB** | 6 GB | 22.64 GB | ~34.16 GB | 4.85 |
| Ultra | **32 GB** | 6 GB | 28.08 GB | ~39.60 GB | 6.21 |

All three tiers share an **11.52 GB** Q4 lookup table in system RAM. SC117 recommends **16–32 GB of system RAM**. Compact + 8K is a starting point for a 6 GB GPU, pending hardware testing. [SC117 tier specifications](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) · [Strata startup requirements](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata)

### How closely do the compressed packs follow the original?

Strata tested three upstream base packs on **36 prompts and 5,760 tokens**, comparing each position with the full-precision BF16 model.

| Upstream base pack | Same next token as BF16 ↑ | Different choice when BF16 was confident ↓ |
| --- | ---: | ---: |
| Compact | 89.3% | 3.69% |
| Balanced | 96.8% | 0.13% |
| Ultra | 97.6% | 0.04% |

“Confident” means BF16 gave its top token at least 90% probability. Chat quality across the SC117 abliterated builds has yet to be compared under the same conditions. [Strata methodology and full results](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata#how-close-is-each-pack-to-the-original)

## Setup options

| First screen | Default | Effect |
| --- | --- | --- |
| Model tier | Compact | Rerun setup to download the weights for a different tier. |
| KV cache | INT8 | Affects memory used to cache conversation calculations. Options are INT8, FP16, FP8, K8V4 and Q4_0. |
| Context | 8K | How much chat history, attachment content and web content fits in one turn. The 1M maximum is untested. |
| Loop | On | Repeats part of inference. May help on complex questions and slow generation. Adds about 147 MB. Requests with images use a single pass. |

To change context or KV cache format, quit Jan from the tray, save your settings in `Qwen Settings.cmd` and reopen `Start-Jan.cmd`. Both settings reuse the same model weights.

| Second screen | What it does |
| --- | --- |
| PDF text | Drop PDFs with selectable text into chat. |
| OCR and layout | Extract content from scanned pages and tables with PaddleOCR. Includes PDF text support. |
| Qwen image understanding | Ask questions about the contents of a picture. |
| YOLOE detection | Locate objects by category and view labeled images. |
| DAVE counting | Draw numbered candidate boxes around similar objects. Includes the YOLOE runtime. |
| CloakBrowser | Jan includes Exa search. Our test required no personal API key. Exa sets the quota. Choose CloakBrowser to open specific webpages. Configure your own authorization, test the connection and enable it in `Qwen Settings.cmd`. |

## What passed on the test desktop

<details>
<summary>Test desktop specifications</summary>

| Component | Tested configuration |
| --- | --- |
| Operating system | Windows 11 Pro for Workstations x64 |
| CPU | AMD Ryzen 7 9800X3D |
| GPU | GeForce RTX 5080 Desktop 16 GB |
| System RAM | 2 × 16 GB, DDR5-6000 CL30 |
| SSD | 4 TB (PCIe 5.0) |

</details>

For v1.0.0 we extracted the release ZIP into a new folder and ran `Install.cmd` with Compact, 8K, INT8, Loop and all add-ons. The first message, follow-up questions, dropping a PDF into chat and continuing the conversation after relaunch all worked.

The same desktop also passed tests for mixed scanned PDFs, native image understanding, YOLOE and DAVE annotations in chat, and Exa search.

When upgrading, keep the old folder and extract the stable release into a **new folder**. Old chats won’t appear in the new window. To continue one, quit the new Jan completely and run `Start-Jan.cmd` in the old folder. Each installation stores its chats in its own `Jan/Data` folder. [Previous preview](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.2) · [Installer source](installer/) · [Build instructions](BUILD.md) · [Third-party notices](THIRD-PARTY-NOTICES.md)

Maintained by rickail1, with development and testing assistance from [OpenAI Codex](https://github.com/codex).
