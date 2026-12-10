# Building the v1.1.0 installer

End users can [download the ready-to-run Windows ZIP](https://github.com/rickail1/qwen-loop-windows/releases/tag/v1.1.0). This directory is for work on the installer. The files under `installer/` follow the paths inside the installer, including setup scripts, the Jan provider bridge, attachment workers and the patched Strata control files.

## Build requirements

- **Python 3.11 or later.** The packager uses only the Python standard library. No `pip install` step is required.
- **[The preview.2 Windows installer ZIP](https://github.com/rickail1/qwen-loop-windows/releases/download/v0.1.0-preview.2/Qwen-Loop-Windows-x64-preview.2.zip).** Place it in the repository root and keep it zipped. It supplies the unchanged third-party files.

Model files and optional tool dependencies are downloaded by `Install.cmd` according to the user's selections. You can build the ZIP without installing those components.

## Build

From the repository root, run

```console
python build_installer.py Qwen-Loop-Windows-x64-preview.2.zip Qwen-Loop-Windows-local.zip
```

Choose an unused output filename. The script verifies the input ZIP's SHA-256, applies the source files and packages the optional components separately. For v1.0.0 we compared every unpacked file, including those in the four nested component archives, with the tested installer. ZIP ordering, timestamps and container hashes can differ between builds. Upstream components retain their own licenses. See `installer/THIRD-PARTY-NOTICES.md`.
