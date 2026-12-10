# Qwen Loop Windows

[简体中文](README.md) · **[Download the Windows x64 installer](https://github.com/rickail1/qwen-loop-windows/releases/download/v1.0.0/Qwen-Loop-Windows-v1.0.0-windows-x64.zip)** · [v1.0.0 release notes and checksums](https://github.com/rickail1/qwen-loop-windows/releases/tag/v1.0.0)

Chat with Qwen on your own Windows PC. The installer prepares the model and runtime, then opens Jan. Optional tools let you drop a PDF or picture into the chat, read scanned pages, ask about an image, or get an annotated picture back.

The first installation needs an internet connection to download the model and components. Once installed, ordinary chat and local attachment processing work offline. When you use web search, your search terms are sent to the search provider.

| Before you download | v1.0.0 |
| --- | --- |
| PC requirements | Windows x64, an NVIDIA GPU, a CUDA 13–capable driver and WebView2. Tested on a **desktop with a Ryzen 7 9800X3D, RTX 5080 16 GB and 32 GB DDR5**. Minimum hardware has yet to be established. |
| Downloads | The installer ZIP is **56.6 MiB**. First run downloads about **24.56 GB** with Compact and the default options, or **28.98 GB** with Compact and all add-ons. The wizard updates the estimate as you choose. |
| Disk space | Extract to a local drive with room for downloads, unpacking and dependency caches. As a planning allowance, leave **15–20 GB** beyond the wizard's download estimate. Peak usage varies with the selected components. |

## First installation

1. Download the **Windows x64 installer** above. Extract the entire ZIP to the folder where you intend to keep it. Setup records that location.
2. Double-click **`Install.cmd`**. The first screen shows the model tier, KV cache format, context size and Loop together. You can keep the defaults of **Compact, INT8, 8K and Loop enabled**. For help choosing, take a screenshot and include your GPU model, VRAM and system RAM when asking an AI assistant.

   ![The installer shows all three tiers, five cache formats, context sizes and the Loop toggle together.](setup-options.png)

3. Click **下一步 (Next)** and choose the features you want. Text PDF reading is selected by default. Local text chat also works with all add-ons unchecked. Click **开始安装 (Install)** and keep the window open while it downloads, verifies and prepares the files. If interrupted, run `Install.cmd` again in the same folder to resume.

   ![The second setup screen shows all six optional features, with text PDF reading selected by default.](setup-addons.png)

4. Jan opens automatically. When you see **Qwen 运行中 (Qwen running)**, type your first message in the empty chat. Use **`Start-Jan.cmd`** for future sessions. To add components later, quit Jan from the system tray and run `Install.cmd` again. Setup reuses model files that pass verification.

   ![Jan opens at an empty conversation with a green Qwen running indicator.](jan-ready.png)

   This screenshot is from the preview. The stable release shows your selected SC117 tier and context size at the top. The green **Qwen 运行中** indicator means you can type.

## Why the installer includes both Jan and Strata

**Jan** is where you type a question, drop a file and read the reply. When you press Send, Jan passes the question to **Strata** on your PC. Strata loads the **Qwen** model you selected, uses your GPU and system memory to run it, and streams the answer back to Jan. Opening `Start-Jan.cmd` starts both programs for you.

The wizard offers model, cache and add-on choices because they affect download size, memory use or what you can do in chat. The installer sets up the chat app and runtime together. Supporting another app or engine would mean adapting and testing follow-up messages, attachments, context settings and relaunch for each combination. This project maintains one tested Jan + Strata setup so a first-time user can open the app and start chatting. [Jan](https://github.com/janhq/jan) · [Strata](https://github.com/Niko1221/Strata)

## Why the stable release offers three SC117 builds

The preview used DealignAI Q4_K_M for long-context chat. The stable release offers three native SC117 packs with the same Qwen4-35B-A3B base and abliteration recipe. Choose how heavily the expert weights are compressed to suit your GPU and download budget.

| Tier | SC117 recommended VRAM | Minimum VRAM (upstream startup floor) | Tier weights | Files including shared table | Avg. bits per expert weight |
| --- | ---: | ---: | ---: | ---: | ---: |
| Compact | **12 GB** | 6 GB | 11.49 GB | ~23.01 GB | 2.13 |
| Balanced | **24 GB** | 6 GB | 22.64 GB | ~34.16 GB | 4.85 |
| Ultra | **32 GB** | 6 GB | 28.08 GB | ~39.60 GB | 6.21 |

All tiers share one **11.52 GB** Q4 lookup table in system RAM. SC117 lists this table for machines with **16–32 GB of system RAM**. On a 6 GB GPU, Compact with an 8K context is a starting point to try. This configuration awaits hardware testing. [SC117 tier specifications](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) · [Strata startup requirements](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata)

### How closely do the compressed packs follow the original?

Strata tested its three upstream base packs on **36 prompts and 5,760 tokens**. At each position it compared the next token (a word or word fragment) each pack would pick with the full-precision BF16 model's choice.

| Upstream base pack | Same next token as BF16 ↑ | Different choice when BF16 was confident ↓ |
| --- | ---: | ---: |
| Compact | 89.3% | 3.69% |
| Balanced | 96.8% | 0.13% |
| Ultra | 97.6% | 0.04% |

“Confident” means BF16 assigned its first choice at least 90% probability. These figures measure quantization fidelity for the base packs. Chat quality across the SC117 abliterated builds still needs a matched evaluation. [Strata methodology and full results](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata#how-close-is-each-pack-to-the-original)

## What the options do

| First-screen option | Default | What changes |
| --- | --- | --- |
| Model tier | Compact | Determines which weights are downloaded. Rerun the installer to download a different tier. |
| KV cache format | INT8 | Affects memory used for cached conversation calculations. Options are INT8, FP16, FP8, K8V4 and Q4_0. |
| Context | 8K | Sets how much chat history, attachment text and web content can fit in one turn. 1M is available and untested in this release. |
| Loop | On | Repeats part of the computation, which may help with complex questions and slow generation. Adds about 147 MB. Picture requests use a single pass automatically. |

To change context or KV cache format, quit Jan from the tray, save your settings in `Qwen Settings.cmd` and reopen `Start-Jan.cmd`. Both settings reuse the same model weights.

| Optional feature | When to select it |
| --- | --- |
| PDF text | Ask questions about a PDF with selectable text. |
| OCR and layout | Extract text and tables from scanned pages using PaddleOCR. Includes PDF text support. |
| Qwen image understanding | Ask questions about the contents of a picture. |
| YOLOE detection | Locate objects by category and view labeled images. |
| DAVE counting | Get numbered candidate boxes for repeated objects and check the annotations. Includes the YOLOE runtime. |
| CloakBrowser | Jan includes Exa search. Our test required no personal API key. The available quota depends on the Exa service at the time of use. Add CloakBrowser if you also want Jan to open specific pages or compare sources. Configure your own authorization, test the connection and enable it in `Qwen Settings.cmd`. |

## What passed on the test desktop

<details>
<summary>Full specifications of the desktop used for testing</summary>

| Component | Tested configuration |
| --- | --- |
| Operating system | Windows 11 Pro for Workstations x64 |
| CPU | AMD Ryzen 7 9800X3D |
| GPU | ZOTAC GAMING GeForce RTX 5080 SOLID CORE 16 GB (desktop, non-OC) |
| System RAM | BIWIN Black Opal DW100, 2 × 16 GB, DDR5-6000 CL30 |
| Motherboard | MSI MPG B850M EDGE TI MAX WIFI |
| SSDs | 2 × 4 TB BIWIN X570 (PCIe 5.0) + 2 × 1 TB Lexar NQ790 (PCIe 4.0) |
| Cooling | Cooler Master Hyper 612 APEX PRO and 4 × Phanteks T30 case fans |
| Power supply | XPG KYBER 850W Gold |
| Case | MSI MAG FORGE 321R AIRFLOW |

</details>

We extracted the final ZIP into a new folder, ran `Install.cmd` and selected Compact, 8K, INT8, Loop and all add-ons. Setup verified previously downloaded inputs, generated the tokenizer and launched its own Jan and Strata. The first reply, a follow-up in the same conversation, a PDF dropped into that chat and a follow-up after quitting and relaunching all worked.

Tests on the same configuration also covered mixed scanned PDFs, native image reading, YOLOE and DAVE annotation links inside chat, and Exa search. Jan connected to the CloakBrowser plugin and correctly reported missing authorization. Authenticated page reading was skipped in this round. Other GPUs, Balanced, Ultra and the remaining context combinations await hardware testing.

If you use the preview, keep it in its original folder and extract v1.0.0 into a **new folder**. Each installation keeps its chats in its own `Jan/Data` folder. Earlier conversations do not appear automatically in the new window. To continue an old chat, fully quit the new Jan and double-click `Start-Jan.cmd` in the old folder. Both installations use local port 8091. [Previous preview](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.2) · [Installer source](installer/) · [Build instructions](BUILD.md) · [Third-party notices](THIRD-PARTY-NOTICES.md)
