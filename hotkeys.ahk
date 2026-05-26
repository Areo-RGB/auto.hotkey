#Requires AutoHotkey v2.0

; --- Launch OCR Daemon ---
try {
    Run('"C:\Users\paul\scoop\apps\python\current\pythonw.exe" "c:\Users\paul\Documents\.projects\autohotkey\ocr_capture.py"', '', 'Hide')
} catch {
}

; --- Clipboard History Setup ---
global ClipboardHistory := []
global MaxHistoryItems := 10
global MButton_Clicks := 0

OnClipboardChange(ClipboardChanged)

ClipboardChanged(Type) {
    if (Type = 1) {
        text := A_Clipboard
        if (text = "")
            return

        ; Remove duplicates
        for index, item in ClipboardHistory {
            if (item = text) {
                ClipboardHistory.RemoveAt(index)
                break
            }
        }

        ClipboardHistory.InsertAt(1, text)
        if (ClipboardHistory.Length > MaxHistoryItems) {
            ClipboardHistory.Pop()
        }
    }
}

; --- Context Menu Setup ---
HistoryMenu := Menu()
PromptMenu := Menu()

MyMenu := Menu()
MyMenu.Add("Copy", MenuCopy)
MyMenu.Add("Paste", MenuPaste)
MyMenu.Add("History", HistoryMenu)
MyMenu.Add("Screenshot", MenuScreenshot)
MyMenu.Add("OCR", MenuOCR)
MyMenu.Add("Execute", MenuExecute)
MyMenu.Add("Prompt", PromptMenu)

RebuildHistoryMenu() {
    try {
        HistoryMenu.Delete()
    } catch {
    }

    if (ClipboardHistory.Length = 0) {
        HistoryMenu.Add("(Empty)", MenuDummy)
        HistoryMenu.Disable("(Empty)")
    } else {
        for index, text in ClipboardHistory {
            ; Create a shortened preview of the text
            preview := StrReplace(text, "`n", " ")
            preview := StrReplace(preview, "`r", "")
            preview := RegExReplace(preview, "\s+", " ")
            preview := Trim(preview)

            if (StrLen(preview) > 30) {
                preview := SubStr(preview, 1, 30) . "..."
            }

            if (preview = "") {
                preview := "[Whitespace]"
            }

            HistoryMenu.Add(index . ": " . preview, MenuPasteHistoryItem.Bind(text))
        }
    }
}

global PromptsFile := A_ScriptDir . "\prompts.json"
global StatsFile := A_ScriptDir . "\prompt_stats.json"

ParseJsonPrompts(jsonText) {
    prompts := []
    pos := 1

    ; Match everything inside curly braces { ... }
    while (pos := RegExMatch(jsonText, '\{([^{}]+)\}', &objMatch, pos)) {
        objContent := objMatch[1]

        title := ""
        promptText := ""

        ; Extract title
        if (RegExMatch(objContent, '"title"\s*:\s*"([^"]*)"', &titleMatch)) {
            title := titleMatch[1]
        }

        ; Extract prompt
        if (RegExMatch(objContent, '"prompt"\s*:\s*"((?:[^"\\]|\\.)*)"', &promptMatch)) {
            promptText := promptMatch[1]
            ; Unescape common JSON escape sequences
            promptText := StrReplace(promptText, '\"', '"')
            promptText := StrReplace(promptText, '\\', '\')
            promptText := StrReplace(promptText, '\/', '/')
            promptText := StrReplace(promptText, '\n', '`n')
            promptText := StrReplace(promptText, '\r', '`r')
            promptText := StrReplace(promptText, '\t', '`t')
        }

        if (title != "" || promptText != "") {
            prompts.Push({title: title, text: promptText})
        }

        pos += objMatch.Len
    }
    return prompts
}

ParseJsonStats(jsonText) {
    stats := Map()
    pos := 1
    while (pos := RegExMatch(jsonText, '"([^"]+)"\s*:\s*(\d+)', &match, pos)) {
        key := match[1]
        val := Integer(match[2])
        stats[key] := val
        pos += match.Len
    }
    return stats
}

LoadStats() {
    if (!FileExist(StatsFile)) {
        return Map()
    }
    try {
        fileContent := FileRead(StatsFile, "UTF-8")
        return ParseJsonStats(fileContent)
    } catch {
        return Map()
    }
}

SaveStats(stats) {
    jsonText := "{\n"
    first := true
    for key, count in stats {
        if (!first) {
            jsonText .= ",\n"
        }
        jsonText .= '  "' . key . '": ' . count
        first := false
    }
    jsonText .= "\n}"
    try {
        if FileExist(StatsFile)
            FileDelete(StatsFile)
        FileAppend(jsonText, StatsFile, "UTF-8")
    } catch {
    }
}

SortPromptsByCount(prompts, stats) {
    for item in prompts {
        item.count := stats.Has(item.title) ? stats[item.title] : 0
    }

    n := prompts.Length
    if (n <= 1)
        return prompts

    loop n - 1 {
        i := A_Index
        maxIdx := i

        loop n - i {
            j := i + A_Index
            if (prompts[j].count > prompts[maxIdx].count) {
                maxIdx := j
            }
        }

        if (maxIdx != i) {
            temp := prompts[i]
            prompts[i] := prompts[maxIdx]
            prompts[maxIdx] := temp
        }
    }
    return prompts
}

LoadPrompts() {
    prompts := []
    if (!FileExist(PromptsFile)) {
        defaultPrompts := '[`n  {`n    "title": "DeepWiki",`n    "prompt": "Can you create a Html wiki for repo. Optimized for AI."`n  }`n]'
        try {
            FileAppend(defaultPrompts, PromptsFile, "UTF-8")
        } catch {
        }
    }

    try {
        fileContent := FileRead(PromptsFile, "UTF-8")
        prompts := ParseJsonPrompts(fileContent)
    } catch {
        prompts.Push({title: "DeepWiki", text: "Can you create a Html wiki for repo. Optimized for AI."})
    }
    return prompts
}

RebuildPromptMenu() {
    try {
        PromptMenu.Delete()
    } catch {
    }

    prompts := LoadPrompts()
    if (prompts.Length = 0) {
        PromptMenu.Add("(Empty prompts.json)", MenuDummy)
        PromptMenu.Disable("(Empty prompts.json)")
    } else {
        stats := LoadStats()
        sortedPrompts := SortPromptsByCount(prompts, stats)

        for index, item in sortedPrompts {
            displayTitle := item.title
            if (displayTitle = "") {
                displayTitle := "Prompt " . index
            }
            PromptMenu.Add(displayTitle, MenuCopyPrompt.Bind(item.text, displayTitle))
        }
    }
}

MenuCopyPrompt(text, title, ItemName, ItemPos, MyMenu) {
    try {
        A_Clipboard := text
        ToolTip("Copied: " . title)
        SetTimer(RemoveToolTip, -1500)

        stats := LoadStats()
        if (stats.Has(title)) {
            stats[title] := stats[title] + 1
        } else {
            stats[title] := 1
        }
        SaveStats(stats)
    } catch {
    }
}

RemoveToolTip() {
    ToolTip()
}

MenuDummy(ItemName, ItemPos, MyMenu) {
}

MenuPasteHistoryItem(text, ItemName, ItemPos, MyMenu) {
    try {
        clipSaved := ClipboardAll()
        A_Clipboard := text
        PerformPaste()
        Sleep(100)
        A_Clipboard := clipSaved
    } catch {
        Send("^v")
    }
}

MenuCopy(ItemName, ItemPos, MyMenu) {
    try {
        A_Clipboard := "" ; Clear clipboard
        Send("^c")        ; Trigger Copy
        if ClipWait(0.5) {
            A_Clipboard := A_Clipboard ; Strip formatting
        }
    } catch {
        ; Fallback
    }
}

MenuPaste(ItemName, ItemPos, MyMenu) {
    PerformPaste()
}

PerformPaste() {
    try {
        ; 1. Check if the clipboard contains rich data or files (CF_BITMAP=2, CF_DIB=8, CF_DIBV5=17, CF_HDROP=15)
        isRichOrFile := DllCall("IsClipboardFormatAvailable", "UInt", 2)
                     || DllCall("IsClipboardFormatAvailable", "UInt", 8)
                     || DllCall("IsClipboardFormatAvailable", "UInt", 17)
                     || DllCall("IsClipboardFormatAvailable", "UInt", 15) ; CF_HDROP (copied files/screenshots)

        if (isRichOrFile) {
            ; If it's an image or file, bypass trimming to allow native Ctrl+V handling
            Send("^v")
            return
        }

        ; 2. Save original clipboard for text trimming
        clipSaved := ClipboardAll()

        ; Retrieve current clipboard as text and trim leading/trailing whitespace
        trimmedText := Trim(A_Clipboard)

        ; Put trimmed text back onto the clipboard
        A_Clipboard := trimmedText

        activeProc := WinGetProcessName("A")
        isBrowser := (activeProc = "chrome.exe" || activeProc = "msedge.exe" || activeProc = "firefox.exe" || activeProc = "opera.exe" || activeProc = "brave.exe")
        isTerminal := (activeProc = "wt.exe" || activeProc = "powershell.exe" || activeProc = "cmd.exe" || activeProc = "bash.exe" || activeProc = "wsl.exe")

        if (isTerminal) {
            Send("^+v") ; Use Ctrl+Shift+V for terminals
        } else if (isBrowser) {
            Send("^v")   ; Standard Paste for browsers
        } else {
            Send("^+v")  ; Plain Text Paste for other applications
        }

        ; Wait a short moment to allow the paste to complete before restoring clipboard
        Sleep(100)
        A_Clipboard := clipSaved
    } catch {
        ; Fallback if anything goes wrong
        Send("^v")
    }
}

MenuScreenshot(ItemName, ItemPos, MyMenu) {
    Send("!1")
}

MenuOCR(ItemName, ItemPos, MyMenu) {
    Send("{PrintScreen}")
}

MenuExecute(ItemName, ItemPos, MyMenu) {
    cmd := Trim(A_Clipboard)
    if (cmd = "")
        return

    sysRoot := EnvGet("SystemRoot")
    if (sysRoot = "")
        sysRoot := "C:\Windows"

    ps1File := A_Temp "\ahk_temp_execute.ps1"
    try {
        if FileExist(ps1File)
            FileDelete(ps1File)
        FileAppend(cmd, ps1File, "UTF-8")
    } catch {
        return ; Fail silently if temp file can't be created
    }

    ; Run the Python-based cmd formatter to clean the temporary .ps1 file
    try {
        pythonExe := "C:\Users\paul\scoop\apps\python\current\pythonw.exe"
        formatterPy := "c:\Users\paul\Documents\.projects\autohotkey\cmd_formatter.py"
        RunWait('"' pythonExe '" "' formatterPy '" "' ps1File '"', '', 'Hide')
    } catch {
        ; Fail silently and proceed with unformatted file if python execution fails
    }

    psPath := sysRoot "\System32\WindowsPowerShell\v1.0\powershell.exe"
    Run('"' psPath '" -NoExit -ExecutionPolicy Bypass -File "' ps1File '"')
}

; --- Hotkeys ---

GetCursorHandle() {
    ci := Buffer(24, 0)
    NumPut("UInt", 24, ci, 0) ; cbSize
    if DllCall("GetCursorInfo", "Ptr", ci.Ptr) {
        return NumGet(ci, 8, "Ptr")
    }
    return 0
}

; Mouse Wheel Click (Middle Click): Double-click triggers screenshot, single-click opens menu/opens link
$MButton::
{
    global MButton_Clicks
    MButton_Clicks += 1
    if (MButton_Clicks = 1) {
        SetTimer(MButton_Timer, -250) ; Wait 250ms for a second click
    } else if (MButton_Clicks = 2) {
        SetTimer(MButton_Timer, 0) ; Cancel timer
        MButton_Clicks := 0
        Send("!1") ; Screenshot action
    }
}

MButton_Timer() {
    global MButton_Clicks
    MButton_Clicks := 0
    try {
        activeProc := WinGetProcessName("A")
        isBrowser := (activeProc = "chrome.exe" || activeProc = "msedge.exe" || activeProc = "firefox.exe" || activeProc = "opera.exe" || activeProc = "brave.exe")

        ; Load the system's shared Hand cursor handle (IDC_HAND = 32649)
        hHandCursor := DllCall("LoadCursor", "Ptr", 0, "Ptr", 32649, "Ptr")
        currentCursor := GetCursorHandle()

        ; Diagnostic log
        logMsg := Format("Proc: {1} | CursorHandle: {2} | HandHandle: {3} | isBrowser: {4}`n", activeProc, currentCursor, hHandCursor, isBrowser)
        FileAppend(logMsg, A_ScriptDir . "\logs\debug.log")

        if (isBrowser && currentCursor = hHandCursor) {
            Click("Middle") ; Perform standard middle click (opens link in new tab)
        } else {
            RebuildHistoryMenu() ; Rebuild dynamically before showing!
            RebuildPromptMenu()  ; Rebuild dynamically before showing!
            MyMenu.Show()
        }
    } catch as err {
        FileAppend("Error: " err.Message "`n", A_ScriptDir . "\logs\debug.log")
        RebuildHistoryMenu()
        RebuildPromptMenu()
        MyMenu.Show()
    }
}

RunPasteAtCursor() {
    try {
        pythonExe := "C:\Users\paul\scoop\apps\python\current\pythonw.exe"
        pastePy := "c:\Users\paul\Documents\.projects\autohotkey\paste_at_cursor.py"
        Run('"' pythonExe '" "' pastePy '"', '', 'Hide')
    } catch {
        Send("^v")
    }
}

; Hotkey 3: Focus window/control under cursor, then paste with Ctrl+V
3::RunPasteAtCursor()

; Hotkey 4: Run Windows Terminal Preview with Gemini YOLO profile
4::Run('C:\Users\paul\AppData\Local\Microsoft\WindowsApps\Microsoft.WindowsTerminalPreview_8wekyb3d8bbwe\wt.exe -p "Gemini YOLO"')

; Hotkey 5: Send Alt + 1
5::Send("!1")

; Hotkey 7: Run Python OCR Selection
7::Send("{PrintScreen}")

; Hotkey 9: Send "/"
9::Send("/")

; --- Screenshot Folder Watcher for OCR ---
global ScreenshotsFolder := "C:\Users\paul\Pictures\Screenshots"
global WatchTicks := 0
global WatchTimer := ""

StartScreenshotWatch() {
    global ScreenshotsFolder, WatchTimer, WatchTicks

    existingFiles := Map()
    Loop Files, ScreenshotsFolder "\*.*" {
        existingFiles[A_LoopFileFullPath] := 1
    }

    Send("{PrintScreen}")

    WatchTicks := A_TickCount
    WatchTimer := ObjBindMethod(ScreenshotWatcher, "Check", existingFiles)
    SetTimer(WatchTimer, 250)
}

class ScreenshotWatcher {
    static Check(existingFiles) {
        global ScreenshotsFolder, WatchTimer, WatchTicks

        ; Timeout after 45 seconds (45000 ms)
        if (A_TickCount - WatchTicks > 45000) {
            SetTimer(WatchTimer, 0)
            return
        }

        Loop Files, ScreenshotsFolder "\*.*" {
            filePath := A_LoopFileFullPath
            if (!existingFiles.Has(filePath)) {
                SetTimer(WatchTimer, 0)
                Sleep(350) ; Wait for Snipping Tool to finish writing file
                Run('"C:\Users\paul\scoop\apps\python\current\pythonw.exe" "c:\Users\paul\Documents\.projects\autohotkey\ocr_capture.py" "' filePath '"')
                return
            }
        }
    }
}
