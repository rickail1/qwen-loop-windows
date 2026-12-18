# Qwen Loop Windows v1.5.0 | Generate and edit images in Jan chat

## What’s new

- **Images in chat** — Describe an image in Chinese, use a single reference image, or choose a square, landscape or portrait format. You can also click “绘图” in the top bar or type `/draw` followed by a space and your prompt. Images are saved to `Jan/Data/Omni`.
- **Advanced image generation** — Optionally install ComfyUI for a local web interface, the Omni workflow and offline node documentation. Ask “What are the default Omni settings?” in chat, then open the web interface to adjust settings and save workflows. Images generated there are saved to `Plugins/Omni/ComfyUI-0.39.0/output`.
- **GPU memory management** — Generating images in chat pauses the Qwen model managed by Jan and restores its previous state afterwards. When using the advanced interface, save your workflow first, then return to Jan and click “停止 ComfyUI”. Closing the browser tab alone leaves the model loaded.

## Usage

Image generation uses [ChatR Labs Omni Uncensored FP8](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized), with no added prompt or output filters. The installer downloads weights directly from upstream under the [Qwen Research License](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE).
