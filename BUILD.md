# Building the v1.0.0 installer

End users can [download the ready-to-run Windows ZIP](https://github.com/rickail1/qwen-loop-windows/releases/tag/v1.0.0). This directory is for work on the installer. The files under `installer/` follow the paths inside the installer, including setup scripts, the Jan provider bridge, attachment workers and the patched Strata control files.

Use Python 3.11 or later. Download [the project's Windows installer from preview.2](https://github.com/rickail1/qwen-loop-windows/releases/download/v0.1.0-preview.2/Qwen-Loop-Windows-x64-preview.2.zip) as the pinned source of unchanged third-party payloads. Keep it zipped. From this directory, run

```console
python build_installer.py Qwen-Loop-Windows-x64-preview.2.zip Qwen-Loop-Windows-local.zip
```

Choose an unused output filename. The script verifies the input ZIP's SHA-256, applies the source files and packages the optional components separately. For v1.0.0 we compared every unpacked file, including those in the four nested component archives, with the tested installer. ZIP ordering, timestamps and container hashes can differ between builds. Upstream components retain their own licenses. See `installer/THIRD-PARTY-NOTICES.md`.
