# Qwen Loop Windows

[简体中文](README.md) · **[Download the Windows x64 installer](https://github.com/rickail1/qwen-loop-windows/releases)** · [1.3.0 release notes](RELEASE-v1.3.0.md#english)

Chat with Qwen on your own Windows PC. Extract the ZIP and double-click `Install.cmd`. The installer downloads your chosen model, configures the local inference engine and opens Jan. When the top bar shows **Qwen 运行中** (Qwen running), send your first message. With the attachment tools installed, you can also drop a PDF or image into the conversation.

| Before you download | |
| --- | --- |
| Which file? | Under **Assets** for 1.3.0, choose `Qwen-Loop-Windows-v1.3.0-windows-x64.zip`, about **56.7 MiB**. Models download during setup. |
| Hardware | Windows x64, a discrete NVIDIA GPU, a CUDA 13–compatible driver and WebView2. |

## First installation

1. **Extract the entire ZIP to the folder where you want to keep it**, then double-click `Install.cmd`. Setup records that location.
2. Choose a model, KV cache format, initial context window and Loop setting on the first screen. If you need help choosing, send an AI assistant a screenshot of the whole page along with your PC specifications.

   ![First setup screen](setup-options.png)

3. Click **下一步** (Next) to choose add-ons. PDF text reading is selected by default. You can skip every add-on for text chat. Click **开始安装** (Install) and leave the window open while setup downloads, checks and prepares the model. If interrupted, reopen `Install.cmd` **in the same folder** to resume and reuse verified files.

   ![Second setup screen](setup-addons.png)

4. Jan opens automatically. Wait for **Qwen 运行中** in the top bar. For future sessions, double-click **`Start-Jan.cmd`** in the installation folder.

   ![Jan ready to chat](jan-ready-v1.0.0.png)

## Choosing a model

Both publishers offer uncensored versions of **Qwen4-35B-A3B**. **SC117** publishes native Strata packs that share an **11.52 GB** lookup table. **DealignAI** embeds the lookup table in each GGUF file, which setup converts locally the first time you select that build.

| Publisher | Build | Main file | Including lookup table | Publisher’s GPU guidance | Minimum VRAM evidence |
| --- | --- | ---: | ---: | ---: | --- |
| SC117 | Compact | 11.49 GB | 23.01 GB | 12 GB | 6 GB (upstream) |
| SC117 | Balanced | 22.64 GB | 34.16 GB | 24 GB | 6 GB (upstream) |
| SC117 | Ultra | 28.08 GB | 39.60 GB | 32 GB | 6 GB (upstream) |
| DealignAI | IQ2_XXS | 22.41 GB | 22.41 GB | 16 GB¹ | Unpublished |
| DealignAI | Q4_K_M | 37.45 GB | 37.45 GB | 24 GB¹ | Unpublished |
| DealignAI | Q6_K | 51.28 GB | 51.28 GB | 32 GB¹ | Unpublished |
| DealignAI | Q8_0 | 59.42 GB | 59.42 GB | 48 GB¹ | Unpublished |

Note: Strata keeps frequently used model weights in VRAM and stores others in system RAM, loading them onto the GPU as needed. In the maintainer’s test, this hybrid mode ran Q4_K_M, a model with *24 GB of VRAM recommended*, on a PC with 16 GB of VRAM and 32 GB of system RAM. The same principle applies to the other models.

¹ DealignAI gives these GPU examples for **llama.cpp with lazy loading**. This installer uses Strata. SC117 recommends 16–32 GB of system RAM. VRAM, system RAM and context length all affect how a build runs. [SC117 model card](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) · [Strata startup requirements](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) · [DealignAI model card](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF)

### How closely do the compressed weights match the original?

| Test | Next-token agreement, smallest to largest build |
| --- | --- |
| Strata upstream base packs, 36 prompts and 5,760 tokens | Compact **89.3%** · Balanced **96.8%** · Ultra **97.6%** |
| DealignAI, publisher’s held-out calibration set | IQ2_XXS **85.88%** · Q4_K_M **93.04%** · Q6_K **95.39%** · Q8_0 **95.59%** |

[Strata methodology](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata#how-close-is-each-pack-to-the-original) · [DealignAI calibration results](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF)

First installation needs an internet connection. After setup, ordinary chat and local attachment processing work offline.

## Changing your setup

| Task | Where to go |
| --- | --- |
| Switch models or add plugins | Quit Jan from the system tray and reopen `Install.cmd`. If you already have the original GGUF, place it in the installation folder’s `models` directory. Setup verifies it before reuse. |
| Change context length or KV cache | Quit Jan from the tray, open `Qwen Settings.cmd`, save and relaunch. Context is how much chat history, attachment text and web content the model can consider in one turn. Choices span **8K–1M**. Cache choices are **INT8, FP16, FP8, K8V4 and Q4_0**. |
| Change Loop | Use the first screen of `Install.cmd`. Loop is on by default and adds about 147 MB. It repeats part of inference, which may help on complex questions and slow generation. |
| Inspect, disable or uninstall plugins | Open `Plugins/Start-Plugin-Manager.cmd`, even when Jan is closed. |

## Upgrade to the new version

1. Quit Jan from the system tray.
2. Download the new installer ZIP and extract it to a new folder. Keep the old folder.
3. Double-click `Install.cmd` in the new folder. When Jan shows **Qwen 运行中** (Qwen running), the upgrade is complete.

## Move old chats (optional)

1. Quit Jan from the system tray.
2. Copy the conversation folders from `Jan\Data\threads` in the old installation into `Jan\Data\threads` in the new one. If Windows finds files with the same name, choose **Skip**.
3. Double-click `Start-Jan.cmd` in the new installation and open your old conversations from the chat list.

[Installer source](installer/) · [Build instructions](BUILD.md) · [Plugin maintenance](installer/Plugins/README.md) · [Jan upgrade guide](installer/Jan/Jan-升级交接.md) · [Third-party notices](THIRD-PARTY-NOTICES.md)

Maintained by rickail1, with development and testing assistance from [OpenAI Codex](https://github.com/codex).
