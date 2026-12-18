# Qwen Loop Windows v1.4.0 | Automatic engine selection and updates to document, image, and browser tools

We’ve reworked the installer and the build process. When you choose a model, the installer now selects the matching version of Strata for you.

## Download and install

Download **`Qwen-Loop-Windows-v1.4.0-windows-x64.zip`** (about 57 MiB). The installer downloads your model and any optional components you select during setup.

You’ll need 64-bit Windows (x64), an NVIDIA GPU with a driver that supports CUDA 13, and WebView2.

1. Extract the ZIP file and double-click `Install.cmd`.
2. Jan opens automatically when setup finishes. From then on, double-click `Start-Jan.cmd` to launch it.

**Coming from an earlier version?** Back up anything you want to keep, quit Jan, and uninstall the old version. Install v1.4.0 in a new folder. The installer won’t transfer your chats, settings, or licenses.

## What’s changed

- **Each model family gets its own engine.** DealignAI models use Strata 0.2.34 with version 0.1.84 of both the control layer and the inference engine. SC117 models still use Strata 0.2.29 and are still available in Compact, Balanced, and Ultra.
- **Document and image tools.** We’ve updated PaddleOCR and PaddleX to 3.8.0. The installer still uses PP-OCRv6 Medium and PP-StructureV3. YOLOE now uses Ultralytics 8.4.246.
- **Browser and runtime updates.** This release includes Node.js 24.24.0 LTS and CloakBrowser 0.8.1 with Chromium 159 and Playwright 1.65.3 for Python. CloakBrowser requires a valid license of your own. Run `Qwen Settings.cmd` to set it up.
- **APK inspection.** We’ve updated JADX Headless MCP to 0.8.2. The tool interface is unchanged.

## Building and verifying the installer

The build tools fetch specific versions of each component, verify file hashes, and check the contents of the installer. They also select regression tests based on what changed.

To build the installer yourself, download `Qwen-Loop-Windows-v1.4.0-installer-source.zip`. You’ll find the SHA-256 checksums for both ZIP files in `SHA256SUMS.txt`.
