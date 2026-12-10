# Qwen 插件管理窗口

双击上级目录的 `Start-Plugin-Manager.cmd`。窗口独立于 Jan，使用 Windows 自带的 PowerShell 和 WPF，固定为浅色。

- `Manager.xaml` 定义侧栏、详情、主题资源、按钮和开关。
- `Window.ps1` 连接视图、自动刷新和用户操作。
- `../Manage-Plugins.ps1 Snapshot` 返回管理器使用的 JSON。`Enable` 和 `Disable` 写回 `../tool-state.json`。插件源数据在 `../tool-catalog.json`。
- 启用状态与运行状态分开显示。支持活动记录的附件工具从 `../activity` 读取实时状态。Strata、原生视觉和 Qwen 专用 Cloak 通过本机服务状态确认连接。其余工具显示「按需调用」。Jan 内置 Exa 和聊天中的 Cloak 开关继续从 Jan 控制。

原生视觉已加载时，详情可以执行 `Release -Id vision`。Cloak 正在使用时，可以通过 `Release -Id cloak` 关闭 Qwen 专用浏览器。退出整个 Qwen 仍从 Jan 操作，按需工人进程会在任务结束后退出。

通过 `UninstallPlan -Id <ID>` 查看将删除的专属路径、受影响的依赖和要保留的共享环境。确认并完全退出 Jan 后，`Uninstall -Id <ID> -PlanToken <预览返回的 Token>` 执行。清单保持条目，界面可显示文件缺失。以后按条目说明装回文件，再启用工具。关闭 Qwen 专用 Cloak 或卸载它的程序时，浏览器资料保存在独立 profile 目录。

新增插件先登记名称、版本、用途、官网、路径和维护说明。`requires` 用于计算运行依赖，`installRequires` 记录安装器联选要求，`uninstall.paths` 只写该插件专属路径，`uninstall.keep` 写会保留的共享环境或用户数据。窗口从清单读取这些信息。托管接口如 Context7 通过开关停用。

`Window.ps1 -CheckUi` 可验证清单、搜索、详情绑定。可附加 `-PreviewDirectory <现有目录>` 输出列表和详情预览。
