# Qwen Loop Windows v1.5.0｜在 Jan 聊天里画图、改图

## 本版变化

- **聊天绘图**　支持中文描述、单张参考图和方形、横向、竖向画幅。也可点击顶栏“绘图”，或输入 `/draw` 加空格和画面描述。生成结果保存在 `Jan/Data/Omni`。
- **高级绘图**　可另选 ComfyUI，包含本机网页、Omni 工作流和离线节点帮助。可以在聊天中先问“Omni 默认参数是什么”，再打开网页调整参数、保存工作流。网页出图保存在 `Plugins/Omni/ComfyUI-0.39.0/output`。
- **显存切换**　聊天绘图会暂停当前 Jan 管理的 Qwen，完成后自动恢复原先的运行状态。使用高级网页时，请先保存工作流，再回 Jan 点击“停止 ComfyUI”。只关闭网页标签不会释放模型。

## 使用范围

绘图采用 [ChatR Labs Omni Uncensored FP8](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized)，模型未附加提示词和输出过滤器。权重由安装器从上游下载，遵循 [Qwen 研究许可](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE)
