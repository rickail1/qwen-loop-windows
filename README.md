# Qwen Loop Windows

[English](README.en.md) · **[下载 Windows x64 安装包](https://github.com/rickail1/qwen-loop-windows/releases)** · [1.3.0 更新说明](RELEASE-v1.3.0.md)

在自己的 Windows 电脑上和 Qwen 聊天。解压后双击 `Install.cmd`，安装器会下载所选模型、配置本机推理引擎并打开 Jan 聊天窗口。看到 **「Qwen 运行中」** 就可以发第一条消息。选装附件工具后，还可以直接把 PDF 或图片拖进聊天框。

| 下载前先看 | |
| --- | --- |
| 下载哪个文件 | 在 1.3.0 的 **Assets** 里选 `Qwen-Loop-Windows-v1.3.0-windows-x64.zip`，约 **56.7 MiB**。模型在安装时下载。 |
| 电脑配置 | Windows x64、NVIDIA 独显、支持 CUDA 13 的驱动、WebView2。 |

## 第一次安装

1. **把 ZIP 全部解压到准备长期存放的文件夹**，再双击里面的 `Install.cmd`。安装器会记住这个位置。
2. 第一页选模型、KV 缓存、初始上下文和 Loop。不知道怎么选，可以把整页截图，连同电脑配置一起发给 AI 解答。

   ![向导第一页](setup-options.png)

3. 点「下一步」选附加功能。默认勾选 PDF 文本读取，只想聊天可以全部不勾选。点「开始安装」后保持窗口打开，等下载、校验和模型准备完成。中断后在**同一目录**重开 `Install.cmd`，安装器会续传并复用校验通过的文件。

   ![向导第二页](setup-addons.png)

4. Jan 自动打开后，等顶部显示 **「Qwen 运行中」**。以后双击根目录的 **`Start-Jan.cmd`** 即可。

   ![Jan 就绪后的聊天窗口](jan-ready-v1.0.0.png)

## 选哪个模型

两位作者都基于 **Qwen4-35B-A3B** 发布了无审查版本。**SC117** 提供 Strata 原生包，三档共用一份 **11.52 GB** 查找表。**DealignAI** 提供 GGUF，查找表已含在文件内，首次使用该档时需要本地转换。

| 作者 | 档位 | 主模型 | 含查找表 | 作者建议显存 | 最低显存参考 |
| --- | --- | ---: | ---: | ---: | --- |
| SC117 | Compact | 11.49 GB | 23.01 GB | 12 GB | 6 GB（上游） |
| SC117 | Balanced | 22.64 GB | 34.16 GB | 24 GB | 6 GB（上游） |
| SC117 | Ultra | 28.08 GB | 39.60 GB | 32 GB | 6 GB（上游） |
| DealignAI | IQ2_XXS | 22.41 GB | - | 16 GB¹ | 未公布 |
| DealignAI | Q4_K_M | 37.45 GB | - | 24 GB¹ | 未公布 |
| DealignAI | Q6_K | 51.28 GB | - | 32 GB¹ | 未公布 |
| DealignAI | Q8_0 | 59.42 GB | - | 48 GB¹ | 未公布 |

注：本项目使用的安装器 Strata 可以实现把常用的模型权重留在显存里，另一部分放在系统内存里，需要时再调入显卡。经作者测试，这种混合模式让配置为 16 GB 显存 + 32 GB 内存的电脑正常运行 *建议 24 GB 显存* 的模型 Q4_K_M，其他模型同理。

¹ DealignAI 的数字来自作者在 **llama.cpp 延迟加载**条件下给出的 GPU 配置示例。[SC117 模型卡](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) · [Strata 启动要求](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata) · [DealignAI 模型卡](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF)

### 量化后，预测和原版有多接近？

一致率表示量化模型和参考模型选中同一个「下一个 token」的比例。两组测试使用的参考模型和测试集不同，适合在各自表内比较。

**Strata 上游基础包** · 36 条提示，共 5,760 个 token

| 档位 | 预测一致率 |
| :--- | ---: |
| Compact | 89.3% |
| Balanced | 96.8% |
| Ultra | 97.6% |

**DealignAI GGUF** · 作者留出的校准集

| 档位 | 预测一致率 |
| :--- | ---: |
| `IQ2_XXS` | 85.88% |
| `Q4_K_M` | 93.04% |
| `Q6_K` | 95.39% |
| `Q8_0` | 95.59% |

[Strata 测试方法](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata#how-close-is-each-pack-to-the-original) · [DealignAI 校准结果](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF)

首次安装需要联网。装好后，普通聊天和本地附件处理可以离线使用。

## 装好后怎么改

| 我要做什么 | 打开哪里 |
| --- | --- |
| 换模型或补装插件 | 从托盘完全退出 Jan，再开 `Install.cmd`。已有原始 GGUF 可以先放进安装目录下的 `models` 文件夹，安装器会校验后复用。 |
| 调整上下文或 KV 缓存 | 从托盘退出 Jan，打开 `Qwen Settings.cmd`，保存后再启动。上下文决定一轮能同时参考多少聊天记录、附件和网页内容。可选 **8K–1M**，缓存可选 **INT8、FP16、FP8、K8V4、Q4_0**。 |
| 开关 Loop | 在 `Install.cmd` 第一页选择。默认开启，额外下载约 147 MB。它会重复部分推理计算，复杂问题可能受益，出字通常稍微变慢。 |
| 查看、停用或卸载插件 | 双击 `Plugins/Start-Plugin-Manager.cmd`，Jan 关闭时也能使用。 |

## 升级到新版

1. 从系统托盘退出 Jan。
2. 下载新版安装包，解压到一个新文件夹，保留旧文件夹。
3. 双击新文件夹里的 `Install.cmd`。等 Jan 显示「Qwen 运行中」，升级就完成了。

## 迁移旧聊天（可选）

1. 从系统托盘退出 Jan。
2. 打开旧安装目录的 `Jan\Data\threads`，复制里面的对话文件夹，粘贴到新安装目录的 `Jan\Data\threads`。如果 Windows 提示有同名文件，选「跳过」。
3. 双击新安装目录的 `Start-Jan.cmd`，在聊天列表里打开旧对话。

[安装器源码](installer/) · [构建说明](BUILD.md) · [插件维护](installer/Plugins/README.md) · [Jan 升级交接](installer/Jan/Jan-升级交接.md) · [第三方组件与许可](THIRD-PARTY-NOTICES.md)

由 rickail1 维护，使用 [OpenAI Codex](https://github.com/codex) 辅助开发和测试。
