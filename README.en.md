# Qwen Loop Windows

[简体中文](README.md) · [Download the Windows installer](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.1)

Run **Qwen4-35B-A3B** locally in Jan. Chat in English or Chinese, read PDFs and images, and enable CloakBrowser if you want web research. The installer sets up Jan, Strata, the DealignAI Q4_K_M model weights, and Loop. Jan opens to a blank conversation with an empty default assistant prompt.

**This package supports Windows x64 with NVIDIA graphics only.** It requires WebView2 and an NVIDIA driver that supports CUDA 13. AMD and Intel GPUs, CPU-only systems, macOS, and Linux are outside the scope of this package.

## Install

1. Download **Qwen-Loop-Windows-x64.zip** from the [release page](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.1) and extract the entire ZIP. A SHA-256 checksum is available alongside it.
2. Double-click **Install.cmd**. The ZIP is about 59 MiB. First-time setup downloads over 40 GB of models and dependencies from upstream and prepares the model files locally. Set aside at least **66 GiB** of free disk space. If a download is interrupted, run the same installer again.
3. Jan opens automatically. Once it shows that Qwen is running, start chatting. Use **Start-Jan.cmd** on subsequent launches or **Qwen Settings.cmd** to change the context window and KV cache format.

## What you can do

| Feature | How it works |
| --- | --- |
| Local chat | Chat, ask follow-up questions, rewrite, or summarize in Jan. After installation, local chat can run offline without a cloud model API key. |
| PDFs, images, and OCR | Drag files into the chat. Read embedded PDF text or use PaddleOCR and PP-StructureV3 for scanned and mixed pages. Qwen can inspect images, and DAVE can estimate counts of repeated objects. |
| Long context | The default is **256K with FP16 KV**. You can select a window from **64K to 1M** and choose **FP16, INT8, FP8, K8V4, or Q4_0** for the KV cache. The model weights remain Q4_K_M. |
| Optional web research | CloakBrowser can search, open pages, retain multiple tabs, and compare sources. It is off by default and uses your own CloakBrowser license. |

To enable web research, set up your CloakBrowser license and test the connection in **Qwen Settings.cmd**, then enable **Qwen CloakBrowser** in **Jan → Settings → MCP Servers**. If a site asks you to sign in or verify that you are human, complete that step in the same tab. Chat inference and attachment processing run locally. Web requests and search terms go to the relevant services and sites when web tools are enabled.

## Tested hardware and results

These checks and experiments used one **Windows x64 PC with an RTX 5080 (16 GB VRAM), 32 GB of system RAM, and an NVMe SSD**.

| Test | Configuration | Result |
| --- | --- | --- |
| Published installer | **256K FP16 KV**, default | Installed in a fresh directory and verified the first local chat, image reading, and DAVE counting. PDF OCR also worked in a directory with Chinese characters. With CloakBrowser enabled, Jan read two public pages. |
| Local long-context experiment | **512K INT8 KV**, with Jan and the browser open | While processing **62,087 input tokens**, the lowest measured available physical memory was about **9.06 GiB**. |
| Near-window-limit experiment | A **512K INT8 KV** candidate configuration | One follow-up with **491,278 actual input tokens** completed and passed **9 of 10 checks**. It made an arithmetic error on the remaining amount. |

These results are from one machine. The driver, system RAM, and storage can affect how a system with the same VRAM behaves. **1M is the highest selectable window. This package has no verified 1M test result yet.** The RTX 5080 configuration above is a tested example. Minimum hardware requirements have yet to be established across more devices.

If a separate Strata instance or another app is already using **port 8091**, stop that service from its own app before launching this copy of Jan.

## Upstream projects and licenses

This is an independent Windows integration of [Jan](https://github.com/janhq/jan), [Strata](https://github.com/Niko1221/Strata), and other upstream projects. See [third-party notices](THIRD-PARTY-NOTICES.md) for component sources and licenses. The release also includes a snapshot of the installer scripts and integration source.
