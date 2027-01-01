# Changelog

## 2.0.0
- Redesigned UI in a restrained Apple-inspired dark frosted-glass aesthetic (obsidian/charcoal surfaces, subtle specular edges, `Graphite`, `macOS Blue`, `Valorant`, and `Emerald` accents).
- Added drag-and-drop phrase reordering (`⋮⋮` handle + `▲`/`▼` buttons).
- Added **Phrase Chains**: assign multiple phrases to the same shortcut; they fire sequentially in the exact user-defined list order with configurable `chain_delay_ms`.
- Added **Shortcut Conflict Dialog** offering 1-click **Swap (`5 ↔ 6`)** or **Add to Chain**.
- Added per-phrase chat target override (`Default`, `All (Shift+Enter)`, `Team (Enter)`).
- Added built-in interactive **Playground** page with simulated animated chat bubbles and pipeline visualization.
- Added **System Tray background mode**, global **Pause/Resume hotkeys**, **Windows autostart toggle** (`HKCU\...\Run`, `--minimized`), single-instance IPC guard, and live **RAM readout**.
- Added **Export / Import JSON** backup and **Duplicate phrase** button.
- Dramatically reduced build & installer size by removing `--collect-all PySide6` and excluding unused Qt modules (`WebEngine`, `3D`, `QML`, `Quick`, `Pdf`, `Multimedia`, `Sql`, etc.).
- Fixed `load_config()` crash on `PermissionError` and 64-bit `GetCurrentProcess()` handle typing in memory readout.

## 1.0.3
- Fixed `Shift+Enter` opening Team chat instead of All chat in Valorant: replaced deprecated `keybd_event(0, scan_code, KEYEVENTF_SCANCODE, 0)` (which dropped the Shift virtual key state) with proper Win32 `SendInput` (`INPUT`/`KEYBDINPUT`) sending both `wVk` and hardware `wScan`.
- Added 3 selectable input compatibility modes: `Hybrid` (default, best for Valorant / UE4 / CS2), `Scan code` (Raw Input / DirectInput), and `Virtual key`.
- Added non-blocking modifier-release guard before opening chat and before pasting (`Ctrl+V`) so held phrase hotkey modifiers never leak into `Shift+Enter` or trigger `Alt+Enter` / `Ctrl+Shift+V`.
- Converted `Shift+Enter` and `Ctrl+V` delivery to a smooth non-blocking step pipeline with clipboard settle delay and prompt unlock.
- Fixed keyboard shortcut capture on Russian/Cyrillic keyboard layouts using layout-independent virtual keys (`nativeVirtualKey`).
- Added Quick Game Presets (`Valorant All`, `Valorant Team`, `CS2 All`, `LoL / Dota All`, `Overwatch`), optional chat prefix, per-phrase enable/disable toggle switch, copy button, and live `Test send (3s)` countdown.
- Added live `SendInput` failure warning (e.g. if a game runs as Administrator).
- Upgraded UI with drifting ambient glow backdrop, pulsing logo mark, mechanical keycap shortcut badges, hover/flash glow phrase cards, animated pipeline visualizer, floating pill toast notifications, smooth page fade transitions, and 4 instant accent themes (`Indigo`, `Valorant`, `Cyber Cyan`, `Emerald`).

## 1.0.2
- Kept the 1.0.1 keyboard and clipboard sequence.
- Sends left Ctrl/Alt/Shift modifiers by their physical scan code for better game compatibility.
- Briefly holds modifier keys before and during the main key event, specifically helping combinations such as Shift+Enter.
- Restored configurable chat-open and post-paste delays (0–1000 ms).
- Preserves the previous working defaults: 170 ms and 180 ms. Legacy presets from the rolled-back 1.1.0 build migrate back to these safe defaults.
- Added Fast, Balanced, and Reliable delay presets.
- Replaced native spin-box arrows with explicit, high-contrast, auto-repeat up/down buttons so the controls stay visible.
- Preserved the original Ctrl+V clipboard paste path.
