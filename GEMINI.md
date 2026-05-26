# AutoHotkey Project Instructions

## Post-Edit Action
After making any modifications to the AutoHotkey scripts in this project (specifically `hotkeys.ahk`), you **MUST** run the reload script to apply the changes to the user's active session.

### How to Reload:
Use the **desktop-commander** MCP server to start the batch file which runs outside the sandbox in the user's interactive desktop session:

* **Tool**: `desktop-commander/start_process`
* **Command**: `c:\Users\paul\Documents\.projects\autohotkey\scripts\reload.bat`
* **Timeout**: `10000`

Always verify that the process starts successfully. This ensures the user's active keyboard and mouse hooks are updated instantly in their session without requiring manual interaction.

## Key Implementations & Troubleshooting

### Browser Link Detection with Middle-Click (MButton)
We implemented a feature where middle-clicking (`MButton`) triggers a custom context menu, *unless* the user is in a browser context (Chrome, Edge, Firefox, Brave, Opera) and hovering over a link, in which case it performs a native middle-click to open the link in a new tab.

#### The Problem:
Modern browsers use sandboxed, hardware-accelerated rendering. Because of this, AutoHotkey's built-in `A_Cursor` variable returns `"Unknown"` instead of `"Hand"` when hovering over links. A simple `if (A_Cursor = "Hand")` check will fail.

#### The Solution:
We query the raw Windows cursor handle directly using DLL calls (`GetCursorInfo` and `LoadCursor`). 
1. **Dynamic Loading**: We fetch the system's shared pointing hand handle at runtime via:
   `hHandCursor := DllCall("LoadCursor", "Ptr", 0, "Ptr", 32649, "Ptr")` (where `32649` is `IDC_HAND`).
2. **Current Cursor Info**: We retrieve the current cursor's active handle using a `GetCursorInfo` helper:
   ```autohotkey
   GetCursorHandle() {
       ci := Buffer(24, 0)
       NumPut("UInt", 24, ci, 0) ; cbSize
       if DllCall("GetCursorInfo", "Ptr", ci.Ptr) {
           return NumGet(ci, 8, "Ptr")
       }
       return 0
   }
   ```
3. **Comparison**: In the `$MButton::` hotkey, we verify if the active window process name is a browser, and if the current cursor handle equals `hHandCursor`. If so, we trigger a standard `Click("Middle")`. This solution is completely robust across reboots, scaling, and system configurations.

## General Rules & Communication Style

### Token Saving & Chat Clutter:
* **No Code Dumps**: It is **NOT** necessary to put the entire edit or complete file contents back into the chat. Only present the specific modified lines (diff-style) or a high-level conceptual explanation of what changed, directing the user to inspect the file themselves. Keep chat responses clean, direct, and concise!
