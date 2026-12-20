# Qwen Loop Windows v2.1.0 | Work with files and create reports in chat

Tell Qwen what you want to do in plain language. For example, “Calculate the total and average price of these three items, write a report, and save it in a new folder on my desktop.” Qwen can write and run Python code in chat, check the results, and save the report to your desktop. No separate Python installation is required.

## Choose when Qwen asks for approval

The current permission mode appears next to the chat input. You can switch modes at any time.

- **Ask for approval** is the default on new installations. Before Qwen runs a command, downloads files, or exports results, you can review the details and deny the operation, allow it once, or allow operations within the same scope for the rest of the chat. Even if you allow code to run in the temporary workspace, saving files to your desktop still requires separate approval.
- **Full access** lets Qwen use these tools without asking each time. Confirm when you enable it. Select “Remember my choice” to keep it after restarting. Otherwise, the app returns to asking for approval on restart.

Full access does not grant Windows administrator privileges. Commands and Python scripts still run in the current chat’s temporary workspace and cannot freely read or write files elsewhere on your computer. Existing plugins retain their own permission controls.

## Download files and save results

- **Process images in batches.** Ask Qwen to resize images with Python, check their dimensions, or summarize the results.
- **Download public files.** Qwen can download images, PDFs, text files, and tabular data in batches from direct public HTTPS links. You can approve a whole batch at once. Files behind a login or available only through an online reader may not be directly downloadable.
- **Save to your desktop.** Downloads and files created in the workspace can go into a new desktop folder. If that folder already exists, the operation stops to protect its contents. Qwen reads back saved files to verify them and lists any failures. Files already saved remain in place if you stop the task.

## Other improvements

- Command execution is enabled by default on new installations. Reconfiguring an installation preserves your existing setting.
- Fixed an issue where denying a command returned an empty error to Qwen and could lead to another approval request.
- Repetitive reasoning detection is now enabled. The system stops the current response when long passages keep repeating. This adds no fixed time limit to normal extended reasoning.

## Known limitation and upgrade instructions

Commands may still occasionally fail to start on some Windows systems. The cause has not been fully established.

If you use an earlier version, extract the new package into a new directory and install it there. Keep your old directory. Chat history, plugin settings, and manga tasks are not migrated automatically.
