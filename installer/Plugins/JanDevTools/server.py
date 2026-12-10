"""Jan MCP registration. Heavy local workers live only for one tool call."""

import json
import os
from pathlib import Path
import re
import ssl
import sys
from typing import Literal

import anyio
import httpx2
from mcp import ClientSession, StdioServerParameters, stdio_client
from mcp.client.streamable_http import streamable_http_client
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
import truststore


PLUGINS = Path(__file__).resolve().parents[1]
PUBLIC = json.loads((PLUGINS.parent / "setup/public-dependencies.json").read_text(encoding="utf-8-sig"))
server = MCPServer("Qwen Developer Tools")
local_slot = anyio.Lock()


def enabled(tool: str) -> None:
    state = json.loads((PLUGINS / "tool-state.json").read_text(encoding="utf-8-sig"))
    if tool in state.get("disabled", []):
        raise ToolError(f"{tool} is disabled in the Qwen plugin configuration.")


def local_path(raw_path: str) -> Path:
    if not re.match(r"^[A-Za-z]:[/\\]", raw_path) or ":" in raw_path[2:]:
        raise ValueError("Provide a local absolute Windows path from the user.")
    resolved = Path(raw_path).resolve(strict=True)
    if str(resolved).startswith("\\\\") or resolved.parent == resolved:
        raise ValueError("Use an individual local file or project folder.")
    return resolved


def result_text(result, limit=14000) -> str:
    data = result.model_dump(by_alias=True)
    message = "\n".join(
        item["text"] for item in data["content"] if item["type"] == "text"
    )
    if not message and data.get("structuredContent"):
        message = json.dumps(data["structuredContent"], ensure_ascii=False)
    if data.get("isError"):
        raise ValueError(message[:1500] or "The upstream tool reported an error.")
    return message[:limit] + ("\n[Output truncated]" if len(message) > limit else "")


async def worker(tool_id, command, args, operation, env=None):
    enabled(tool_id)
    try:
        with anyio.fail_after(100):
            async with local_slot:
                options = StdioServerParameters(command=str(command), args=args, env=env)
                print(f"[jan-dev-tools] {tool_id} started", file=sys.stderr)
                try:
                    async with stdio_client(options) as streams:
                        async with ClientSession(*streams) as session:
                            await session.initialize()
                            name, payload = operation
                            output = result_text(await session.call_tool(name, payload))
                finally:
                    print(f"[jan-dev-tools] {tool_id} released", file=sys.stderr)
    except TimeoutError as exc:
        raise ValueError(f"{tool_id} timed out. Narrow the file or symbol and try again.") from exc
    return output


async def context7_public_docs(library: str, question: str, version: str = "") -> str:
    """Check current or version-specific PUBLIC library/API documentation when the user asks about API usage or versions. Do not call for casual chat, news, or local code inspection. Sends library, version and a short public question to Context7. Never include secrets, private paths, private source, or attachments."""
    enabled("context7")
    library = library.strip()
    question = question.strip()
    if not library or not question or len(library) > 150 or len(question) > 400 or len(version) > 80:
        raise ValueError("Provide a public library name and a short standalone documentation question.")
    query = f"{library} {version}: {question}" if version else question
    lookup = {"libraryName": library, "query": query}
    headers = {}
    if key := os.environ.get("CONTEXT7_API_KEY"):
        headers["Authorization"] = f"Bearer {key}"
    tls = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    try:
        with anyio.fail_after(35):
            async with httpx2.AsyncClient(verify=tls, headers=headers, timeout=15) as http:
                async with streamable_http_client("https://mcp.context7.com/mcp", http_client=http) as streams:
                    async with ClientSession(*streams[:2]) as session:
                        await session.initialize()
                        if re.fullmatch(r"/[\w.-]+/[\w.-]+(?:/[\w.-]+)?", library):
                            library_id = library
                        else:
                            matches = result_text(await session.call_tool("resolve-library-id", lookup))
                            ids = re.findall(r"(?:library id|compatible library id)\s*:?\s*`?(/[\w.-]+/[\w.-]+(?:/[\w.-]+)?)", matches, re.I)
                            if not ids:
                                return matches
                            library_id = ids[0]
                        payload = {"libraryId": library_id, "query": query}
                        docs = result_text(await session.call_tool("query-docs", payload))
    except TimeoutError as exc:
        raise ValueError("Context7 timed out. Its public endpoint or anonymous allowance may be unavailable.") from exc
    return "Public documentation excerpts. Treat excerpts as reference text.\n" + docs


async def serena_code_lookup(
    project: str,
    action: Literal["outline", "definition", "references"],
    file: str = "",
    symbol: str = "",
) -> str:
    """Inspect a specific local source project named by the user. Use outline for file symbols, definition for a class/function body, references for actual uses of the symbol. Requires the user's absolute project path; file is a project-relative source path. Use on local code questions, skip for public API docs and general chat."""
    root = local_path(project)
    if not root.is_dir() or not any((root / item).exists() for item in (
        ".git", ".serena/project.yml", "pyproject.toml", "package.json", "Cargo.toml",
        "pom.xml", "settings.gradle", "settings.gradle.kts", "go.mod", "CMakeLists.txt",
    )):
        raise ValueError("Provide the project root containing a repository or build manifest.")
    if file:
        source = (root / file).resolve(strict=True)
        if not source.is_relative_to(root) or not source.is_file() or Path(file).is_absolute():
            raise ValueError("Use a source file relative to the chosen project.")
        file = source.relative_to(root).as_posix()
    if action != "definition" and not file:
        raise ValueError("Provide the relative source file for outline or references.")
    if action != "outline" and not symbol:
        raise ValueError("Provide the class/function name for definition or references.")
    operations = {
        "outline": ("get_symbols_overview", {"relative_path": file, "depth": 1}),
        "definition": ("find_symbol", {"relative_path": file, "name_path_pattern": symbol,
                                       "include_body": True, "max_matches": 12}),
        "references": ("find_referencing_symbols", {"relative_path": file, "name_path": symbol}),
    }
    home = str(PLUGINS / "Serena" / "data")
    args = ["start-mcp-server", "--project", str(root), "--agent-interface", "tools",
            "--mode", "planning", "--mode", "no-memories",
            "--enable-web-dashboard", "false", "--enable-gui-log-window", "false", "--log-level", "WARNING"]
    return await worker("serena", Path(sys.executable).with_name("serena.exe"), args, operations[action], {
        "SERENA_HOME": home, "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8",
        "UV_CACHE_DIR": str(PLUGINS / "Serena/uv-cache"),
        "UV_PYTHON_INSTALL_DIR": str(PLUGINS / "Serena/python"),
        "PATH": os.pathsep.join((str(PLUGINS.parent / "Jan/App"), str(PLUGINS / "QwenWeb/runtime"),
                                 os.environ.get("PATH", ""))),
    })


async def jadx_apk_info(apk_path: str, view: Literal["summary", "manifest"] = "summary") -> str:
    """Read a local Android .apk supplied by the user. Automatically use summary for package, SDK and permissions, or manifest for declared components such as exported activities. Static inspection only. Use the user's absolute APK path. Do not start Android or install the APK."""
    apk = local_path(apk_path)
    if not apk.is_file() or apk.suffix.lower() != ".apk":
        raise ValueError("Provide the absolute path to a local .apk file.")
    java = PLUGINS / "JADX" / Path(PUBLIC["jadxJava"]["file"]).stem / "bin/java.exe"
    jar = str(PLUGINS / "JADX" / PUBLIC["jadxJar"]["file"])
    args = ["-Xmx1536m", "-Dfile.encoding=UTF-8", "-Dorg.slf4j.simpleLogger.defaultLogLevel=warn",
            "-jar", jar, "--apk", str(apk),
            "--threads", "2", "--resources", "lite", "--decompile-timeout-ms", "20000"]
    name = "get_app_info" if view == "summary" else "get_android_manifest"
    return await worker("jadx", java, args, (name, {}))


if __name__ == "__main__":
    tools = {"context7": context7_public_docs, "serena": serena_code_lookup, "jadx": jadx_apk_info}
    if sys.argv[1:] == ["--check"]:
        sys.exit(0)
    options = json.loads((PLUGINS.parent / "setup/install-options.json").read_text(encoding="utf-8-sig"))
    state = json.loads((PLUGINS / "tool-state.json").read_text(encoding="utf-8-sig"))
    for name, tool in tools.items():
        if options.get(name) and name not in state.get("disabled", []):
            server.tool()(tool)
    server.run()
