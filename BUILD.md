# Qwen Loop Windows 开发与发布

用户只需解压发行包并运行 `Install.cmd`。每次发行都采用全新安装。安装器不会查找旧版，也不复制用户资料。

## 一次开发，两个运行环境

公开源码以此目录为根。维护工具只读取登记的安装模板和依赖，成品 ZIP 只作为输出。本机工作环境保留专用的服务管理、路径、浏览器会话与授权逻辑。不要从运行目录打包 Jan/Data 或浏览器资料。安装器自带的四个初始数据模板经过哈希校验。

1. 在 `changes.json` 填写本次涉及的组件和影响类型。运行 `python -B release.py plan` 查看建议版本和测试清单。
2. 在本机根目录下维护时运行 `python -B release.py compare --local ..`。它核对登记的代码、控制层覆盖、引擎文件、变更过的 Python 包、Node 和 JADX。缺失或发生偏移时先处理差异。
3. `python -B release.py sync --local ..` 只从本机导入已登记、上次两边相同、公开端未另改的共用代码。专用适配或 Strata 覆盖差异会中止导入。手工复核专用适配后，更新 `shared-files.json` 对应的 UTF-8 无 BOM、LF 文本哈希。检查变更，勿批量放行。
4. 开发时只跑受影响的测试。正式候选要完成全选新装、可选项检查和启动回归。版本、测试结论及中文发布说明交由维护人确认。

## 版本规则

以最后公开稳定版为基准，按一次发行中对用户影响最大的一项决定。不要根据需求条数、开发时间或构建次数加号。

| changes.json 的 impact | 何时使用 | 从 1.3.0 起算 |
| --- | --- | --- |
| internal | 仅开发流程、文档或重复构建 | 沿用 1.3.0，不另发稳定版 |
| fix | 修复原有功能、安全补丁或兼容修复 | 1.3.1 |
| feature | 新增兼容功能、插件、模型或新的资源配置能力 | 1.4.0 |
| major | 维护者明确指定发布新主版本 | 2.0.0 |
| breaking | 移除公开功能、破坏既有接口或改变支持基线 | 2.0.0 |

发行范围确认后再改 `versions.lock.json` 的 candidate。内部构建按文件哈希区分。发布成功并核对远端后才推进 baseRelease 和 baseline。不要反复改已发布的同名文件。

## 增加模型或插件

- 同系列、同加载方式的模型在 `installer/setup/downloads.json` 的 tiers 中登记唯一档位、author、file、bytes、固定 URL 和 SHA-256。向导按 author 分组并自动计算容量。SC117 必须匹配既有模型文件命名。新架构或新量化格式需要适配加载器、视觉和上下文，并用真实权重测试。
- 插件在 `installer/setup/all-tools.json` 登记 ID、功能说明、相对路径、feature、依赖、验收方法和必需文件。feature 指向安装选项，常驻项填 null。复用已有选项时无需修改配置过滤器。需要新的独立选项时，一并修改 Wizard.xaml、Wizard.ps1、Setup.ps1，按需修改 MCP 注册、运行与卸载逻辑。
- 在 `components.json` 登记测试组。新能力应加入实际样例和断言，不能只做导入测试。新源文件加入 `source-files.json`，共用代码还需明确同步方式。可选归档分组见 `build_installer.py` 的 component 函数。
- 上游下载锁见 `versions.lock.json`。原安装器未变更的依赖保留在 downloads.json、public-dependencies.json 和各组的 wheels 文件中。构建器按锁定的变更替换 URL、SHA-256 和字节数。检查新增的传递依赖，勿让安装器临时选择最新版。
- SC117 与 DealignAI 分别锁定版本，当前均使用 Strata 0.2.40 控制层和 Qwen4 专用引擎 strata-q4-lite 0.1.94。共同覆盖位于 `installer/setup/control-overlay`，按系列差异位于 `overlays`。变更上游时应将新旧官方文件与适配文件做三方比较，再更新覆盖文件。不要把仅适用一种模型的二进制文件名换到另一种模型上。

## 构建与核验

使用 Windows x64、Python 3.11 或以上、curl 和 Windows PowerShell。本地构建不需要 GitHub 令牌。首次构建会下载并校验锁定的底包与浏览器依赖，后续复用缓存。输出目录须为空。

```powershell
python -B -m unittest discover -s tests -v
python -B release.py plan
python -B release.py package --cache .cache --out dist/candidate
python -B release.py verify --cache .cache --out dist/candidate
```

在本机项目构建时给 package 加 `--local ..`，使用已有的 `../.team/release-cache`。源码包在独立目录也可以构建。候选目录仅含 Windows 安装 ZIP、维护源码 ZIP 和 SHA256SUMS.txt。verify 会检查发布资产集合、哈希、内外层文件、归档位置、大小和内容。运行命令不会推送或发布。

## 实机验收

在空目录解压候选 ZIP。使用合成资料，从 Install.cmd 进入，选择模型及选项。检查首次启动、Jan 顶栏、停止和退出。测试应在独立目录进行，避免启动另一个正在占用同一端口或浏览器授权的会话。

```powershell
powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File tests/wizard.ps1 -Install $TestRoot
python -B tests/check_install.py $TestRoot --changed --apk $ApiDemos
python -B tests/check_install.py $TestRoot --apk $ApiDemos --online-model
```

测试前将 TestRoot 和 ApiDemos 设为绝对路径。JADX 样例是 Appium ApiDemos 3.1.0 的调试 APK。完整测试用全选安装，模型测试需检查 8091 上运行的确实是当前测试实例。检查 512K 时另查日志中的双循环加载记录及视觉释放。窗口声明值与填满上下文的压力测试分别记录。浏览器授权、外部服务以及未实测的其他模型单独报告。
