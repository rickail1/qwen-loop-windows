# Qwen Loop Windows

[简体中文](README.md) · [Download the Windows installer](https://github.com/rickail1/qwen-loop-windows/releases/tag/v0.1.0-preview.2)

Chat with Qwen and read PDFs and images on your own PC. Double-click the installer, wait for Jan to open, and send your first message. Web research is optional and can be enabled later.

**For Windows x64 PCs with NVIDIA graphics only.** You need WebView2 and an NVIDIA driver that supports CUDA 13. The tested PC had an **RTX 5080 with 16 GB of VRAM and 32 GB of system RAM**. Minimum hardware requirements have yet to be established.

**Download and disk space.** The installer ZIP is about 59 MiB. First-time setup downloads over 40 GB. Allow at least 66 GiB of free space on the installation drive.

## First-time setup

1. Download [**Qwen-Loop-Windows-x64-preview.2.zip**](https://github.com/rickail1/qwen-loop-windows/releases/download/v0.1.0-preview.2/Qwen-Loop-Windows-x64-preview.2.zip) and **extract it fully to the folder where you plan to keep it**. Setup records that location. Keep the folder structure after installation.
2. Double-click **Install.cmd**. Leave the window open while it downloads and verifies the files and prepares the model. If the download is interrupted, run the same file again to resume.
3. Jan opens automatically. Once the status shows **Qwen 运行中** (Qwen running), you can send your first message in the blank chat or drag in an image or PDF. Use **Start-Jan.cmd** next time.

![Jan is ready, with an empty chat box.](jan-ready.png)

## What each part does

**Jan** is the chat window. **Qwen** is the model that answers you, and **Strata** runs it on your PC. **Loop** is already set up. You can chat or drag a PDF or image into the conversation. **OCR** reads text from scans. **CloakBrowser** is an optional tool for web research. The defaults are ready to use on the tested PC.

After installation, chat and attachment processing can run offline. To enable web research, open **Qwen Settings.cmd**, set up your own CloakBrowser license, test the connection, then enable it and save. You can also enable it in **Jan → Settings → MCP Servers**. CloakBrowser can open pages and compare sources. Search terms and web requests go to the relevant service or website when you use it.

## Optional settings

The **context window** is how much material the model can consider in one turn, including chat history, attachments, and text returned by web tools. Larger windows usually use more memory. The **KV cache format** affects the memory used for that context. The installer defaults to **256K with FP16 KV**, which was used for the first-time setup tests. The model weights remain **Q4_K_M** when you change these settings.

To make a change, **quit Jan completely from the Windows system tray**, then open **Qwen Settings.cmd**. Select your context window and KV format, save, and reopen with **Start-Jan.cmd**. Context options range from 64K to 1M, with FP16, INT8, FP8, K8V4, and Q4_0 cache formats. **The 1M option has yet to be verified.**

In a separate **512K INT8 KV** experiment on the same **RTX 5080 16 GB + 32 GB RAM** PC, one follow-up processed **491,278 actual input tokens** and passed 9 out of 10 checks. The remaining-balance calculation was wrong. The experiment also used a **3 GiB VRAM reserve, unbuffered model reads, and a Windows page file set to 24 GiB initially and 48 GiB at most**. Selecting 512K and INT8 in the public installer does not reproduce all of those settings.

## Releases and upstream components

The release page includes a SHA-256 checksum and an installer source snapshot. See [third-party notices](THIRD-PARTY-NOTICES.md) for component sources, licenses, and download details. If another Strata instance or service is already using local **port 8091**, stop it from its own app before opening this copy of Jan.
