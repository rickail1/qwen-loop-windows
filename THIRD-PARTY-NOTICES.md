# 第三方组件与上游来源

这是独立整理的 Windows 安装集成。Jan、Strata、CloakBrowser 和各模型均来自各自的上游项目。

## 随安装包分发的组件

| 组件 | 许可和来源 |
| --- | --- |
| Strata 控制层的适配文件 | Strata 原项目采用 MIT。[SC117 适配基线](https://github.com/Niko1221/Strata/releases/tag/v0.2.29) · [DealignAI 适配基线](https://github.com/Niko1221/Strata/releases/tag/v0.2.34) · [MIT 许可](https://github.com/Niko1221/Strata/blob/v0.2.29/LICENSE)；本包保留版权和许可并附上可读的适配源码。 |
| Jan 的本地运行适配 | Jan 由 Menlo Research 开发，采用 Apache-2.0。原版 Jan 安装器在首次安装时从官方下载，适配代码独立存放。[Jan v0.8.8 许可](https://github.com/janhq/jan/blob/v0.8.8/LICENSE) |
| DAVE 源码 | Jer Pelhan，MIT。保留在 `Plugins/DAVE/upstream/LICENSE`。本包的 Windows 运行适配与上游代码分开存放。[DAVE](https://github.com/jerpelhan/DAVE) |
| 7-Zip 的便携解包组件 | 本包用到 7-Zip 的部分组件，按组件文件内的 GNU LGPL 及附带说明分发。[7-Zip 主页及源码](https://www.7-zip.org/) · [用于解包的 25.01 版](https://github.com/ip7z/7zip/releases/tag/25.01) |
| OpenAI CLIP 的 Python 组件 | 随包 `clip-1.0.dist-info/licenses` 保留 MIT 许可。[CLIP](https://github.com/openai/CLIP) |
| Playwright 和 Playwright MCP | Apache-2.0。发行物的 LICENSE、NOTICE 和第三方许可随对应模块保留。[Playwright](https://github.com/microsoft/playwright) · [Playwright MCP](https://github.com/microsoft/playwright-mcp) |
| CloakBrowser 的 Python 客户端 | MIT，许可保留在对应 `.dist-info`。浏览器本体由上游在用户启用时提供，受单独条款约束。[客户端](https://github.com/CloakHQ/CloakBrowser) · [浏览器条款](https://github.com/CloakHQ/CloakBrowser/blob/main/BINARY-LICENSE.md) |
| 浏览器客户端依赖 | 单独的 Python 依赖保留各自的 `.dist-info` 许可，位于 `Plugins/QwenWeb/lib` 下。 |

## 安装时从上游取得的组件

安装器从固定地址获取 Jan、Strata 控制层和引擎、Node.js、SC117、DealignAI 模型与 Strata Loop、DAVE 权重、PyMuPDF 和附件工具依赖。校验值位于 `setup/downloads.json`、`setup/public-dependencies.json` 及各依赖锁定文件中。上游软件及模型按各自许可使用。

- [Node.js v24.24.0](https://nodejs.org/dist/v24.24.0/) · [Node.js 及内含第三方软件许可](https://github.com/nodejs/node/blob/v24.24.0/LICENSE)
- [DAVE 作者发布的权重目录](https://drive.google.com/drive/folders/10O4SB3Y380hcKPIK8Dt8biniVbdQ4dH4)
- [PyMuPDF 1.27.2.3 及对应源码](https://pypi.org/project/PyMuPDF/1.27.2.3/#files) · [PyMuPDF 许可说明](https://pymupdf.readthedocs.io/en/latest/about.html#license-and-copyright)
- [DealignAI GGUF 模型](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF) · [DealignAI Community License](https://huggingface.co/dealignai/Qwen4-35B-A3B-UNCENSORED-GGUF/blob/main/LICENSE)
- [SC117 模型](https://huggingface.co/SC117/Qwen4-35B-A3B-abliterated-Strata) · [Strata Loop](https://huggingface.co/strata-engine/Qwen4-35B-A3B-Strata)
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR) · [YOLOE](https://docs.ultralytics.com/models/yoloe/)

- [Crawl4AI 0.9.6](https://pypi.org/project/Crawl4AI/0.9.6/) · [Apache-2.0](https://github.com/unclecode/crawl4ai/blob/main/LICENSE). Optional PyPI wheels retain their own license files.

- Optional developer tools: [Context7 hosted MCP](https://github.com/upstash/context7), [Serena 2.1.0](https://pypi.org/project/serena-agent/2.1.0/), [JADX Headless MCP v0.8.2](https://github.com/1013503897/jadx-headless-mcp/releases/tag/v0.8.2), and [Eclipse Temurin 21](https://adoptium.net/temurin/). Their distributions retain their upstream notices.

## Omni

选装组件由安装器直接从上游下载，包括 [ComfyUI 0.39.0](https://github.com/Comfy-Org/ComfyUI/tree/v0.39.0)、[Omni](https://huggingface.co/chatrlabs/Qwen-Image-2.1-Uncensored-Omni-Quantized) 和 [配套权重](https://huggingface.co/Comfy-Org/Qwen-Image-2.1)。模型遵循 [Qwen Research License](https://huggingface.co/Qwen/Qwen-Image-2.1/blob/main/LICENSE)，仅限非商业研究和评估。Built with Qwen.

## 漫画翻译

选装时下载 [Manga Translator UI 3.0.4](https://github.com/hgmzhn/manga-translator-ui/releases/tag/v3.0.4)、[检测和断行模型](https://www.modelscope.cn/models/hgmzhn/manga-translator-ui)、[背景修复权重](https://huggingface.co/dreMaz/AnimeMangaInpainting) 与 [HanLP](https://github.com/hankcs/HanLP) 字符表和配置。各资源的来源和校验值见 [依赖清单](installer/setup/public-dependencies.json)。
