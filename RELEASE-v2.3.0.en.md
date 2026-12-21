# Qwen Loop Windows v2.3.0 | Preview saved manga pages after stopping a batch

## See what's ready

In the same chat, ask “Which pages have been saved?” or “Show me the translation of page 1 without resuming.” The preview reads the cached image from the latest batch in that chat. It leaves translation paused. If you don't specify a page, you'll see the first saved page.

Previews show the image as it was saved. Later edits in the output folder won't appear in chat. For batches started in earlier versions or if the cache is missing, open the original output folder.

## Resume a batch

- If the full folder path you sent earlier is still in the chat context, Qwen can reuse it. Review the source and output folders before approving. If you used the folder picker, select the folder again.
- You can resume a batch of uploaded images without adding more pages first. Keep the same originals in the same order to reuse earlier results.
- For a single page, the tool tells Qwen when the translated image has been saved. Jan attaches the preview automatically.

## Installation

Extract the Windows x64 package to a new folder and run `Install.cmd`. Keep your previous installation. Chats, plugin settings and manga jobs do not migrate automatically.
