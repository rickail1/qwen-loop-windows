# Qwen Loop Windows v2.0.0 | Batch manga translation in Jan

Select **漫画翻译** during setup. The wizard also enables vision. Once installed, Jan can translate English and Japanese manga into Simplified Chinese and letter the pages locally. Try a single page first.

## Send images or choose a folder

- **Upload several pages.** Jan processes them in upload order. To add pages, send the new images in the same chat and ask Qwen to continue the batch. Open the output folder in the latest reply.
- **Choose a folder.** Ask Qwen to translate and letter a folder of manga, approve the request and pick the folder. Jan reads top-level PNG, JPEG and WebP files in natural filename order. It keeps your originals and saves the translated pages in a sibling folder ending in `_中文`.
- **Resume a batch.** The top bar shows how many pages have been saved. Send the same images in the same order or select the original folder again. Jan checks existing pages and flags conflicting files.

## Translation and lettering

Later pages can reuse names and places recorded earlier in the batch. Chinese line wrapping tries to keep words together. Compare names, small vertical text and titles with the originals, especially if a speech bubble contains only punctuation.

## Other improvements

- Continue editing the last generated image in the same chat.
- Jan now reconnects once if the top bar fails to load on startup.

If you have an older version, install this one in a new folder. Keep the old folder. Setup does not migrate chats, plugin settings or manga jobs.
