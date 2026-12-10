"""Start or reuse the dedicated local CloakBrowser, initially minimized.

Use open_browser() and new_background_page() to open a tab without focusing the window.
Leaving the context detaches the caller and leaves the browser running.
Use --status to check for an existing session and --start to start one on demand.
"""

import argparse
import asyncio
import json
import msvcrt
import os
import re
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import ProxyHandler, build_opener
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent / "lib"))

from cloakbrowser import launch_persistent_context
from cloakbrowser.config import IGNORE_DEFAULT_ARGS
from cloakbrowser.license import resolve_license_key
from playwright._impl import out_of_process
from playwright._impl._driver import compute_driver_executable, get_driver_env
from playwright._impl.transport import Transport
from playwright.sync_api import sync_playwright


INSTALL_DIR = Path(__file__).resolve().parent
PROFILE_DIR = INSTALL_DIR / "profile"
CACHE_DIR = INSTALL_DIR / "cache"
PORT_FILE = PROFILE_DIR / "DevToolsActivePort"
STARTUP_LOCK = INSTALL_DIR / "startup.lock"
HOST_LOG = INSTALL_DIR / "browser-host.log"
LOCAL_HTTP = build_opener(ProxyHandler({}))


class WindowsDriverTransport(Transport):
    """Run the Playwright driver over standard subprocess streams on Windows."""

    async def connect(self):
        self._finished = self._loop.create_future()
        self._stopping = False
        executable, cli = compute_driver_executable()
        self._process = subprocess.Popen(
            [executable, cli, "run-driver"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            env=get_driver_env(),
            creationflags=subprocess.CREATE_NO_WINDOW,
        )

    def send(self, message):
        data = self.serialize_message(message)
        self._process.stdin.write(len(data).to_bytes(4, "little") + data)
        self._process.stdin.flush()

    def _read_message(self):
        stream = self._process.stdout
        header = stream.read(4)
        if len(header) != 4:
            raise EOFError("Playwright driver closed its output stream.")
        size = int.from_bytes(header, "little")
        data = stream.read(size)
        if len(data) != size:
            raise EOFError("Playwright driver closed its output stream mid-message.")
        return self.deserialize_message(data)

    async def run(self):
        try:
            while not self._stopping:
                message = await asyncio.to_thread(self._read_message)
                if not self._stopping:
                    self.on_message(message)
        except (EOFError, OSError, ValueError) as error:
            if not self._stopping and not self.on_error_future.done():
                self.on_error_future.set_exception(error)
        finally:
            try:
                self.request_stop()
                await asyncio.to_thread(self._wait_for_driver_exit)
            finally:
                self._process.stdout.close()
                self._finished.set_result(None)

    def request_stop(self):
        if self._stopping:
            return
        self._stopping = True
        self._process.stdin.close()

    def _wait_for_driver_exit(self):
        try:
            self._process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()

    async def wait_until_stopped(self):
        await self._finished


@contextmanager
def windows_driver_transport():
    # asyncio's overlapped pipe setup is denied in local Codex sessions.
    # Keep Playwright's protocol and browser API, changing only driver I/O.
    original_transport = out_of_process.PipeTransport
    out_of_process.PipeTransport = WindowsDriverTransport
    try:
        yield
    finally:
        out_of_process.PipeTransport = original_transport


def run_browser_host():
    """Own the restorable browser window independently of any Work chat."""
    license_key = resolve_license_key()
    if not license_key:
        raise RuntimeError("Set up your CloakBrowser license in Qwen Settings first.")

    CACHE_DIR.mkdir(exist_ok=True)
    PROFILE_DIR.mkdir(exist_ok=True)
    os.environ.setdefault("CLOAKBROWSER_CACHE_DIR", str(CACHE_DIR))

    context = launch_persistent_context(
        PROFILE_DIR,
        headless=False,
        license_key=license_key,
        viewport=None,
        args=["--no-startup-window", "--remote-debugging-address=127.0.0.1", "--remote-debugging-port=0"],
        ignore_default_args=[*IGNORE_DEFAULT_ARGS, "about:blank"],
        timeout=0,
    )
    try:
        context.wait_for_event("close", timeout=0)
    finally:
        context.close()


def running_endpoint():
    try:
        port_text, socket_path = PORT_FILE.read_text(encoding="ascii").splitlines()
        port = int(port_text)
        if not 1 <= port <= 65535 or not re.fullmatch(
            r"/devtools/browser/[\da-fA-F-]+", socket_path
        ):
            return None
        origin = f"127.0.0.1:{port}"
        with LOCAL_HTTP.open(f"http://{origin}/json/version", timeout=0.4) as response:
            endpoint = json.load(response).get("webSocketDebuggerUrl")
        if endpoint == f"ws://{origin}{socket_path}":
            return endpoint
    except (OSError, ValueError):
        pass
    return None


@contextmanager
def startup_lock(deadline):
    with STARTUP_LOCK.open("a+b") as lock:
        while True:
            lock.seek(0)
            try:
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError("Another task is still starting CloakBrowser.") from None
                time.sleep(0.2)
        try:
            yield
        finally:
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_UNLCK, 1)


def create_initial_window(endpoint):
    """Create the first browser window without bringing it to the foreground."""
    with windows_driver_transport(), sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(endpoint, no_defaults=True, timeout=10000)
        session = browser.new_browser_cdp_session()
        try:
            session.send("Target.createTarget", {
                "url": "about:blank",
                "newWindow": True,
                "windowState": "minimized",
                "focus": False,
            })
        except Exception:
            session.send("Browser.close")
            raise


def get_or_start_endpoint(timeout=50):
    current = running_endpoint()
    if current:
        return current
    if not resolve_license_key():
        raise RuntimeError("先在 Qwen 设置中完成 CloakBrowser 授权，再使用联网工具。")
    deadline = time.monotonic() + timeout
    with startup_lock(deadline):
        endpoint = running_endpoint()
        if endpoint:
            return endpoint

        with HOST_LOG.open("wb") as log:
            host = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "--host"],
                cwd=INSTALL_DIR,
                stdin=subprocess.DEVNULL,
                stdout=log,
                stderr=subprocess.STDOUT,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
            )
        while time.monotonic() < deadline:
            endpoint = running_endpoint()
            if endpoint:
                create_initial_window(endpoint)
                return endpoint
            if host.poll() is not None:
                raise RuntimeError(f"CloakBrowser 未能启动。请检查授权、并发实例和联网。日志：{HOST_LOG}")
            time.sleep(0.2)
        if host.poll() is None:
            host.terminate()
    raise TimeoutError(f"CloakBrowser did not become ready. See {HOST_LOG}")


@contextmanager
def open_browser():
    """Attach to the persistent profile. Exiting leaves the browser open."""
    endpoint = get_or_start_endpoint()
    with windows_driver_transport(), sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(endpoint, no_defaults=True, timeout=10000)
        yield browser.contexts[0]


def new_background_page(context):
    """Create a tab without restoring or focusing the browser window."""
    tab_url = f"about:blank#{uuid4().hex}"
    session = context.browser.new_browser_cdp_session()
    try:
        with context.expect_page(lambda page: page.url == tab_url, timeout=10000) as tab:
            session.send("Target.createTarget", {"url": tab_url, "background": True})
        return tab.value
    finally:
        session.detach()


def stop_browser():
    """Close only the already-running browser for this dedicated profile."""
    endpoint = running_endpoint()
    if not endpoint:
        print("Qwen CloakBrowser was not running.")
        return 0
    with windows_driver_transport(), sync_playwright() as playwright:
        browser = playwright.chromium.connect_over_cdp(endpoint, no_defaults=True, timeout=4000)
        try:
            browser.new_browser_cdp_session().send("Browser.close")
        except Exception:
            if running_endpoint():
                raise
    deadline = time.monotonic() + 5
    while running_endpoint() and time.monotonic() < deadline:
        time.sleep(0.1)
    if running_endpoint():
        raise RuntimeError("Qwen CloakBrowser did not stop.")
    print("Qwen CloakBrowser stopped.")
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", nargs="?", help="HTTP or HTTPS page to open in a new tab")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--status", action="store_true", help="Check for a running browser without starting one")
    mode.add_argument("--start", action="store_true", help="Start or reuse the minimized browser without navigating")
    mode.add_argument("--stop", action="store_true", help="Close the dedicated browser without starting it")
    mode.add_argument("--host", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.url and (args.status or args.start or args.stop or args.host):
        parser.error("the URL cannot be combined with a mode option")
    if args.status:
        if running_endpoint():
            print("CloakBrowser is running.")
            return 0
        print("CloakBrowser is not running.")
        return 1
    if args.host:
        run_browser_host()
        return 0
    if args.stop:
        return stop_browser()
    if not args.url:
        get_or_start_endpoint(timeout=300 if args.start else 50)
        print("CloakBrowser is ready.")
        return 0
    target = urlsplit(args.url)
    if target.scheme not in {"http", "https"} or not target.hostname:
        parser.error("provide an HTTP or HTTPS URL")

    with open_browser() as context:
        page = new_background_page(context)
        response = page.goto(args.url, wait_until="domcontentloaded", timeout=30_000)
        print(f"HTTP {response.status if response else 'unknown'} | {page.title()} | {page.url}")
        return 0 if response and response.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
