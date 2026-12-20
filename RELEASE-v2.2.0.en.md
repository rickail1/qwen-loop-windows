# Qwen Loop Windows v2.2.0 | Preview manga translations and process files in chat

## Manga translation

With the manga component enabled, send a Japanese or English page and ask for a Simplified Chinese translation. Open the preview in chat to see the full-size image.

For a chapter, attach multiple pages or paste a local folder path from the Windows address bar. After confirmation, the tool processes PNG, JPEG and WebP files in that folder in filename order, excluding subfolders. Originals are preserved. Translated pages go into a sibling folder with the suffix _中文.

- The status shows the processing stage and updates elapsed time every second.
- If single-page recognition fails, the tool can retry once with an installed fallback recognizer.
- After stopping, view completed pages in the output folder. To resume, send the same path again without changing the files or their order. Displaying results from interrupted batches in chat can still fail.

## Attachments and web material

- Chat accepts WebP and indicates when it uses a converted copy or the first frame. Keeping originals uses local disk space.
- With command execution enabled, Qwen can import chat attachments into the temporary workspace under your permission settings, process files in Python and export results to the desktop.
- With the relevant browser tools enabled, Qwen can read authorized pages and download accessible files to the workspace. Complete any sign-in yourself in the browser.

## Installation

Extract the Windows x64 package to a new folder and run Install.cmd. Keep the previous installation. Chats, plugin settings and manga jobs do not migrate automatically.