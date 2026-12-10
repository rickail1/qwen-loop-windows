# Jan developer tools

Select Context7, Serena or JADX on the second installer screen. Jan registers the selected tools with its local MCP service. Context7 sends a short public query to its hosted endpoint. Serena looks up symbols in a trusted local project, and JADX reads the manifest of a local APK. Both local workers exit after each request. The first lookup for a language can download language-server dependencies.

The installer creates a private Python environment using the bundled interpreter and Jan’s uv. The Python packages are pinned in `setup/DevTools-wheels.txt`, `setup/Serena-wheels.txt` and `setup/Serena-source.txt`. JADX uses the JAR and private Temurin JRE pinned in `setup/public-dependencies.json`. Use `Manage-Plugins.ps1` with IDs `context7`, `serena` and `jadx` to toggle installed tools, then restart Jan.
