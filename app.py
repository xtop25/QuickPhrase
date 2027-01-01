from __future__ import annotations

import ctypes
import gc
import json
import os
import sys
import time
import uuid
from collections import defaultdict
from ctypes import wintypes
from pathlib import Path
from typing import Callable, Optional

from PySide6.QtCore import QAbstractNativeEventFilter, QByteArray, QMimeData, Qt, QTimer
from PySide6.QtGui import QAction, QFont, QIcon, QPixmapCache
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from input_engine import (
    INPUT_MODES,
    MOD_NOREPEAT,
    WM_HOTKEY,
    build_chord_steps,
    build_paste_steps,
    build_typewriter_steps,
    expand_phrase_variables,
    held_modifiers,
    is_process_elevated,
    parse_hotkey,
    release_modifiers,
    shortcut_signature,
)
from system_utils import (
    get_foreground_process_name,
    get_process_memory_mb,
    is_autostart_enabled,
    play_subtle_tick,
    set_autostart_enabled,
)
from ui_widgets import (
    AnimatedStackedWidget,
    BrandEmblem,
    ChatBubble,
    KeyCapRow,
    KeyCaptureEdit,
    MonochromeCanvas,
    OverlayOSD,
    PhraseCard,
    PhraseListContainer,
    PipelineVisualizer,
    SectionCard,
    SidebarItem,
    SliderControl,
    StatusDot,
    ToastBanner,
    ToggleSwitch,
    TopPillTabs,
)

APP_NAME = "QuickPhrase"
APP_VERSION = "2.1.0"
IPC_SERVER_NAME = "QuickPhrase_SingleInstance_IPC"

# Built-in game profiles: (id, open_chat, send_key, input_mode, open_ms, paste_ms, prefix, exe_list)
GAME_PROFILES = [
    ("valorant_all", "Shift+Enter", "Enter", "hybrid", 170, 180, "", ["valorant-win64-shipping.exe", "valorant.exe"]),
    ("valorant_team", "Enter", "Enter", "hybrid", 170, 180, "", []),
    ("cs2_all", "Y", "Enter", "hybrid", 150, 160, "", ["cs2.exe"]),
    ("moba_all", "Shift+Enter", "Enter", "hybrid", 160, 170, "", ["league of legends.exe", "dota2.exe"]),
    ("overwatch", "Enter", "Enter", "hybrid", 150, 160, "", ["overwatch.exe"]),
    ("general", "Enter", "Enter", "hybrid", 80, 90, "", []),
]

OSD_POSITIONS = ["top_right", "top_center", "bottom_right", "bottom_center", "top_left"]

TRANSLATIONS = {
    "en": {
        "tab_phrases": "Phrases",
        "tab_profiles": "Profiles",
        "tab_playground": "Playground",
        "tab_settings": "Settings",
        "side_phrases": "Phrases",
        "side_all": "All Phrases",
        "side_active": "Active Only",
        "side_chains": "Chains",
        "side_paused": "Paused",
        "side_profiles": "Game Profiles",
        "side_playground": "Playground",
        "side_settings": "Configuration",
        "phrases_title": "Phrases",
        "phrases_sub": "Drag cards to reorder. Assign the same key to multiple phrases to build a sequence chain.",
        "add_phrase": "+ New Phrase",
        "search": "Filter by name, text, or key...",
        "phrase_count": "{active}/{total} active",
        "empty_title": "No phrases configured",
        "empty_text": "Create a phrase, bind a key, or group multiple phrases on one shortcut.",
        "no_results": "No matches",
        "no_results_text": "Adjust the search filter or category.",
        "edit": "Edit",
        "delete": "Delete",
        "drag_tip": "Drag to reorder (sets chain order)",
        "move_up_tip": "Move up",
        "move_down_tip": "Move down",
        "play_tip": "Simulate in Playground",
        "copy_tip": "Copy text",
        "dup_tip": "Duplicate phrase",
        "toggle_tip": "Enable or pause shortcut",
        "chain_tip": "Chain step {pos} of {total}",
        "mode_badge_all": "ALL",
        "mode_badge_team": "TEAM",
        "copied_toast": "Copied to clipboard",
        "sent_toast": "Sent: {name}",
        "chain_toast": "Chain {pos}/{total}: {name}",
        "send_blocked": "Input blocked by Windows (target app may be elevated).",
        "phrase_added": "Phrase added",
        "phrase_updated": "Phrase updated",
        "phrase_duplicated": "Phrase duplicated",
        "phrase_deleted": "Phrase deleted",
        "phrase_swapped": "Swapped ({a} ↔ {b})",
        "phrase_chained": "Chained on {shortcut}",
        "phrase_reordered": "Order updated",
        "phrase_enabled": "Binding enabled",
        "phrase_disabled": "Binding paused",
        "pause_btn": "Pause",
        "resume_btn": "Resume",
        "status_paused": "Paused",
        "status_ready": "Ready",
        "status_sending": "Sending",
        "status_unsaved": "Unsaved",
        "profiles_title": "Game Profiles",
        "profiles_sub": "One-click chat presets with optional automatic switching by active game window.",
        "profile_valorant_all": "Valorant · All",
        "profile_valorant_team": "Valorant · Team",
        "profile_cs2_all": "CS2 · All",
        "profile_moba_all": "LoL / Dota · All",
        "profile_overwatch": "Overwatch",
        "profile_general": "Desktop / General",
        "profile_applied": "Profile: {name}",
        "profile_auto_badge": "Auto: {exe}",
        "profile_manual_badge": "Manual",
        "playground_title": "Playground",
        "playground_sub": "Test chains, dynamic variables ({time}, {rand:a|b}, {n}), and pipeline timing locally.",
        "pg_clear": "Clear",
        "pg_send_selected": "Real Test (3s)",
        "pg_triggers_lbl": "Trigger Simulation",
        "pg_chain_running": "Chain ({pos}/{total})",
        "settings_title": "Configuration",
        "settings_sub": "Input engine, timings, on-screen display, and system behavior.",
        "card_kb_title": "Input & Delivery",
        "card_kb_sub": "Configure chat bindings and Windows SendInput mode",
        "card_timing_title": "Timings & Chains",
        "card_timing_sub": "Fine-tune chat open, paste, chain, and cooldown delays",
        "card_osd_title": "Overlay & Feedback",
        "card_osd_sub": "Floating screen OSD, audio tick, and clipboard behavior",
        "card_sys_title": "System & Profiles",
        "card_sys_sub": "Auto-switching, startup, tray mode, and data backup",
        "lbl_profile": "Active Profile",
        "lbl_open_key": "Open Chat Key",
        "lbl_send_key": "Send Key",
        "lbl_input_mode": "Input Method",
        "lbl_delivery": "Text Delivery",
        "lbl_prefix": "Global Prefix",
        "lbl_prefix_hint": "Optional (e.g. /all )",
        "lbl_char_delay": "Typewriter Delay",
        "lbl_open_delay": "Chat Open Delay",
        "lbl_paste_delay": "Post-Paste Delay",
        "lbl_chain_delay": "Chain Interval",
        "lbl_cooldown": "Trigger Cooldown",
        "lbl_osd_enable": "Screen OSD",
        "lbl_osd_pos": "OSD Position",
        "lbl_osd_dur": "OSD Duration",
        "lbl_osd_op": "OSD Opacity",
        "lbl_sound": "Audio Tick",
        "lbl_restore_clip": "Restore Clipboard",
        "lbl_auto_switch": "Auto-Switch by Game",
        "lbl_autostart": "Launch at Login",
        "lbl_tray": "Minimize to Tray",
        "lbl_lang": "Language",
        "mode_hybrid": "Hybrid (Vk+Scan)",
        "mode_scancode": "Raw Scan Code",
        "mode_vk": "Virtual Key",
        "deliv_paste": "Clipboard (Ctrl+V)",
        "deliv_type": "Unicode Typewriter",
        "osd_top_right": "Top Right",
        "osd_top_center": "Top Center",
        "osd_bottom_right": "Bottom Right",
        "osd_bottom_center": "Bottom Center",
        "osd_top_left": "Top Left",
        "step_release": "Release",
        "step_open": "Open",
        "step_paste": "Paste",
        "step_send": "Send",
        "test_send": "Test (3s)",
        "test_countdown": "Focus target window… {sec}s",
        "test_done": "Test sent",
        "test_sample": "QuickPhrase test [{time}]",
        "autostart_saved": "Autostart enabled",
        "autostart_off": "Autostart disabled",
        "autostart_error": "Autostart error: {err}",
        "tray_hidden_title": "QuickPhrase minimized",
        "tray_hidden_msg": "Running quietly in background.",
        "tray_show": "Show Window",
        "tray_quit": "Exit",
        "tray_open_folder": "Settings Folder",
        "open_folder": "Folder",
        "export_json": "Export",
        "import_json": "Import",
        "exported_toast": "Exported JSON",
        "imported_toast": "Imported {count} phrases",
        "import_error": "Import failed: {err}",
        "reset": "Reset",
        "save": "Save",
        "saved": "Saved",
        "saved_at": "Saved: {path}",
        "add_title": "New Phrase",
        "edit_title": "Edit Phrase",
        "phrase_name": "Label (optional)",
        "phrase_name_hint": "e.g. All-chat opener",
        "phrase_text": "Message",
        "phrase_text_hint": "Message text… supports {time}, {date}, {clip}, {rand:a|b}, {n}",
        "vars_hint": "Insert variable:",
        "phrase_shortcut": "Hotkey",
        "shortcut_hint": "Click and press key",
        "chat_target_label": "Chat Target",
        "chat_target_default": "Profile Default",
        "chat_target_all": "All (Shift+Enter)",
        "chat_target_team": "Team (Enter)",
        "char_count": "{count} chars",
        "cancel": "Cancel",
        "add": "Create",
        "save_changes": "Apply",
        "missing_text": "Enter message text first.",
        "missing_shortcut": "Assign a hotkey first.",
        "invalid_shortcut": "Unsupported key combination.",
        "conflict_title": "Hotkey Conflict",
        "conflict_desc_swap": "«{shortcut}» is assigned to «{other}».\nSwap keys ({old} ↔ {shortcut}) or chain them together?",
        "conflict_desc_chain": "«{shortcut}» is used by {count} phrase(s).\nAdd this phrase to the sequence chain?",
        "conflict_swap": "Swap ({old} ↔ {new})",
        "conflict_chain": "Add to Chain",
        "delete_title": "Delete Phrase?",
        "delete_text": "This phrase will be removed.",
        "reset_title": "Reset Configuration?",
        "reset_text": "Restore default settings and clear phrases?",
        "yes_reset": "Reset",
        "hotkey_conflict": "Could not bind {shortcut} (used by another app).",
        "hotkeys_unavailable": "Windows only.",
        "hotkey_limit": "Some bindings failed to register.",
        "unnamed": "Untitled",
        "delete_confirm": "Delete",
        "ram_label": "{mb:.0f} MB",
    },
    "ru": {
        "tab_phrases": "Фразы",
        "tab_profiles": "Профили",
        "tab_playground": "Песочница",
        "tab_settings": "Настройки",
        "side_phrases": "Фразы",
        "side_all": "Все фразы",
        "side_active": "Активные",
        "side_chains": "Цепочки",
        "side_paused": "На паузе",
        "side_profiles": "Профили игр",
        "side_playground": "Песочница",
        "side_settings": "Параметры",
        "phrases_title": "Фразы",
        "phrases_sub": "Перетаскивай карточки, чтобы задать порядок. Один бинд на несколько фраз создаёт цепочку.",
        "add_phrase": "+ Новая фраза",
        "search": "Поиск по названию, тексту или клавише...",
        "phrase_count": "{active}/{total} акт.",
        "empty_title": "Фраз пока нет",
        "empty_text": "Создай фразу, назначь бинд или объедини несколько фраз на одной клавише.",
        "no_results": "Ничего не найдено",
        "no_results_text": "Измени фильтр или строку поиска.",
        "edit": "Изм.",
        "delete": "Удалить",
        "drag_tip": "Перетащи для смены порядка (влияет на цепочки)",
        "move_up_tip": "Выше",
        "move_down_tip": "Ниже",
        "play_tip": "Проверить в Песочнице",
        "copy_tip": "Копировать текст",
        "dup_tip": "Дублировать",
        "toggle_tip": "Включить или поставить на паузу",
        "chain_tip": "Шаг цепочки {pos} из {total}",
        "mode_badge_all": "ОБЩ",
        "mode_badge_team": "КОМ",
        "copied_toast": "Скопировано",
        "sent_toast": "Отправлено: {name}",
        "chain_toast": "Цепочка {pos}/{total}: {name}",
        "send_blocked": "Windows заблокировала ввод (игра от администратора?).",
        "phrase_added": "Фраза добавлена",
        "phrase_updated": "Фраза обновлена",
        "phrase_duplicated": "Создана копия",
        "phrase_deleted": "Фраза удалена",
        "phrase_swapped": "Обмен ({a} ↔ {b})",
        "phrase_chained": "Добавлено в цепочку ({shortcut})",
        "phrase_reordered": "Порядок обновлён",
        "phrase_enabled": "Бинд включён",
        "phrase_disabled": "Бинд на паузе",
        "pause_btn": "Пауза",
        "resume_btn": "Вкл.",
        "status_paused": "Пауза",
        "status_ready": "Готово",
        "status_sending": "Отправка",
        "status_unsaved": "Не сохранено",
        "profiles_title": "Профили игр",
        "profiles_sub": "Пресеты под игры в один клик и автопереключение по активному окну.",
        "profile_valorant_all": "Valorant · Общий",
        "profile_valorant_team": "Valorant · Командный",
        "profile_cs2_all": "CS2 · Общий",
        "profile_moba_all": "LoL / Dota · Общий",
        "profile_overwatch": "Overwatch",
        "profile_general": "Рабочий стол / Общий",
        "profile_applied": "Профиль: {name}",
        "profile_auto_badge": "Авто: {exe}",
        "profile_manual_badge": "Вручную",
        "playground_title": "Песочница",
        "playground_sub": "Проверяй цепочки, переменные ({time}, {rand:а|б}, {n}) и задержки без запуска игры.",
        "pg_clear": "Очистить",
        "pg_send_selected": "Тест в окне (3с)",
        "pg_triggers_lbl": "Запуск симуляции",
        "pg_chain_running": "Цепочка ({pos}/{total})",
        "settings_title": "Параметры",
        "settings_sub": "Движок ввода, тайминги, экранный оверлей и системные опции.",
        "card_kb_title": "Ввод и доставка",
        "card_kb_sub": "Клавиши чата, режим SendInput и способ вставки",
        "card_timing_title": "Тайминги и цепочки",
        "card_timing_sub": "Задержки открытия чата, вставки, цепочек и анти-спам",
        "card_osd_title": "Оверлей и отклик",
        "card_osd_sub": "Экранный OSD-индикатор, звуковой клик и буфер обмена",
        "card_sys_title": "Система и профили",
        "card_sys_sub": "Автосмена профиля по игре, автозапуск, трей и экспорт",
        "lbl_profile": "Текущий профиль",
        "lbl_open_key": "Открыть чат",
        "lbl_send_key": "Отправить",
        "lbl_input_mode": "Режим ввода",
        "lbl_delivery": "Способ ввода",
        "lbl_prefix": "Общий префикс",
        "lbl_prefix_hint": "Необязательно (напр. /all )",
        "lbl_char_delay": "Задержка печати",
        "lbl_open_delay": "Пауза открытия чата",
        "lbl_paste_delay": "Пауза после вставки",
        "lbl_chain_delay": "Пауза в цепочке",
        "lbl_cooldown": "Кулдаун бинда",
        "lbl_osd_enable": "Экранный OSD",
        "lbl_osd_pos": "Позиция OSD",
        "lbl_osd_dur": "Длительность OSD",
        "lbl_osd_op": "Прозрачность OSD",
        "lbl_sound": "Звуковой отклик",
        "lbl_restore_clip": "Восстанавливать буфер",
        "lbl_auto_switch": "Автосмена по игре",
        "lbl_autostart": "Автозапуск Windows",
        "lbl_tray": "Сворачивать в трей",
        "lbl_lang": "Язык",
        "mode_hybrid": "Гибрид (Vk+Scan)",
        "mode_scancode": "Скан-коды (Raw)",
        "mode_vk": "Виртуальные (VK)",
        "deliv_paste": "Буфер (Ctrl+V)",
        "deliv_type": "Печать (Unicode)",
        "osd_top_right": "Справа сверху",
        "osd_top_center": "Сверху по центру",
        "osd_bottom_right": "Справа снизу",
        "osd_bottom_center": "Снизу по центру",
        "osd_top_left": "Слева сверху",
        "step_release": "Сброс",
        "step_open": "Открыть",
        "step_paste": "Вставить",
        "step_send": "Отправить",
        "test_send": "Тест (3с)",
        "test_countdown": "Кликни в окно… {sec}с",
        "test_done": "Тест отправлен",
        "test_sample": "Тест QuickPhrase [{time}]",
        "autostart_saved": "Автозапуск включён",
        "autostart_off": "Автозапуск выключен",
        "autostart_error": "Ошибка автозапуска: {err}",
        "tray_hidden_title": "QuickPhrase свёрнут",
        "tray_hidden_msg": "Работает в фоне в системном трее.",
        "tray_show": "Открыть",
        "tray_quit": "Выход",
        "tray_open_folder": "Папка настроек",
        "open_folder": "Папка",
        "export_json": "Экспорт",
        "import_json": "Импорт",
        "exported_toast": "Сохранено в JSON",
        "imported_toast": "Импортировано: {count}",
        "import_error": "Ошибка импорта: {err}",
        "reset": "Сброс",
        "save": "Сохранить",
        "saved": "Сохранено",
        "saved_at": "Сохранено: {path}",
        "add_title": "Новая фраза",
        "edit_title": "Изменить фразу",
        "phrase_name": "Название (необяз.)",
        "phrase_name_hint": "Например: Колл в общий чат",
        "phrase_text": "Текст сообщения",
        "phrase_text_hint": "Текст… поддерживаются {time}, {date}, {clip}, {rand:а|б}, {n}",
        "vars_hint": "Переменные:",
        "phrase_shortcut": "Бинд",
        "shortcut_hint": "Нажми и введи клавишу",
        "chat_target_label": "Куда отправлять",
        "chat_target_default": "Из профиля",
        "chat_target_all": "Общий (Shift+Enter)",
        "chat_target_team": "Командный (Enter)",
        "char_count": "{count} симв.",
        "cancel": "Отмена",
        "add": "Создать",
        "save_changes": "Применить",
        "missing_text": "Введи текст сообщения.",
        "missing_shortcut": "Назначь клавишу бинда.",
        "invalid_shortcut": "Неподдерживаемое сочетание.",
        "conflict_title": "Бинд уже занят",
        "conflict_desc_swap": "«{shortcut}» назначен на «{other}».\nПоменять бинды ({old} ↔ {shortcut}) или объединить в цепочку?",
        "conflict_desc_chain": "«{shortcut}» уже используется ({count} фраз).\nДобавить эту фразу в цепочку?",
        "conflict_swap": "Поменять ({old} ↔ {new})",
        "conflict_chain": "В цепочку",
        "delete_title": "Удалить фразу?",
        "delete_text": "Фраза будет удалена.",
        "reset_title": "Сбросить настройки?",
        "reset_text": "Вернуть стандартные параметры и очистить фразы?",
        "yes_reset": "Сбросить",
        "hotkey_conflict": "Не удалось занять {shortcut} (занят другой программой).",
        "hotkeys_unavailable": "Только Windows.",
        "hotkey_limit": "Часть биндов не зарегистрирована.",
        "unnamed": "Без названия",
        "delete_confirm": "Удалить",
        "ram_label": "{mb:.0f} МБ",
    },
}

DEFAULT_CONFIG = {
    "language": "ru",
    "active_profile": "valorant_all",
    "open_chat": "Shift+Enter",
    "send_message": "Enter",
    "chat_prefix": "",
    "input_mode": "hybrid",
    "delivery_mode": "paste",
    "typewriter_delay_ms": 8,
    "open_delay_ms": 170,
    "paste_delay_ms": 180,
    "chain_delay_ms": 280,
    "cooldown_ms": 250,
    "osd_enabled": True,
    "osd_position": "top_right",
    "osd_duration_ms": 1400,
    "osd_opacity": 92,
    "sound_enabled": False,
    "restore_clipboard": True,
    "auto_switch_profile": False,
    "run_in_background": True,
    "autostart": False,
    "phrases": [],
}


def config_path() -> Path:
    base = os.environ.get("APPDATA")
    if base:
        return Path(base) / APP_NAME / "settings.json"
    return Path.home() / ".config" / APP_NAME / "settings.json"


def _clean_phrase_item(item: dict) -> Optional[dict]:
    if not isinstance(item, dict):
        return None
    text = str(item.get("text", ""))
    shortcut = str(item.get("shortcut", ""))
    if not text.strip() or not shortcut.strip():
        return None
    cm = str(item.get("chat_mode", "default"))
    if cm not in ("default", "all", "team"):
        cm = "default"
    try:
        cnt = max(0, int(item.get("counter", 0)))
    except (TypeError, ValueError):
        cnt = 0
    return {
        "id": str(item.get("id") or uuid.uuid4()),
        "title": str(item.get("title", "")),
        "text": text,
        "shortcut": shortcut,
        "enabled": bool(item.get("enabled", True)),
        "chat_mode": cm,
        "counter": cnt,
    }


def load_config() -> dict:
    path = config_path()
    try:
        if not path.exists():
            cfg = json.loads(json.dumps(DEFAULT_CONFIG))
            cfg["autostart"] = is_autostart_enabled()
            return cfg
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Invalid settings format")
        config = json.loads(json.dumps(DEFAULT_CONFIG))
        config.update({k: data[k] for k in DEFAULT_CONFIG if k in data})
        if config.get("language") not in TRANSLATIONS:
            config["language"] = "ru"
        if config.get("input_mode") not in INPUT_MODES:
            config["input_mode"] = "hybrid"
        if config.get("delivery_mode") not in ("paste", "typewriter"):
            config["delivery_mode"] = "paste"
        if config.get("osd_position") not in OSD_POSITIONS:
            config["osd_position"] = "top_right"
        if config.get("active_profile") not in {p[0] for p in GAME_PROFILES}:
            config["active_profile"] = "valorant_all"

        config["chat_prefix"] = str(config.get("chat_prefix") or "")
        config["open_chat"] = str(config.get("open_chat") or "Shift+Enter")
        config["send_message"] = str(config.get("send_message") or "Enter")
        config["autostart"] = is_autostart_enabled() if os.name == "nt" else bool(config.get("autostart", False))

        for bkey in ("osd_enabled", "sound_enabled", "restore_clipboard", "auto_switch_profile", "run_in_background"):
            config[bkey] = bool(config.get(bkey, DEFAULT_CONFIG[bkey]))

        for ikey, mn, mx in (
            ("typewriter_delay_ms", 0, 30),
            ("open_delay_ms", 0, 1000),
            ("paste_delay_ms", 0, 1000),
            ("chain_delay_ms", 60, 2000),
            ("cooldown_ms", 0, 2000),
            ("osd_duration_ms", 600, 3000),
            ("osd_opacity", 50, 100),
        ):
            try:
                config[ikey] = max(mn, min(mx, int(config.get(ikey, DEFAULT_CONFIG[ikey]))))
            except (TypeError, ValueError):
                config[ikey] = DEFAULT_CONFIG[ikey]

        cleaned = []
        if isinstance(config.get("phrases"), list):
            for item in config["phrases"]:
                c = _clean_phrase_item(item)
                if c:
                    cleaned.append(c)
        config["phrases"] = cleaned
        return config
    except Exception:
        fallback = json.loads(json.dumps(DEFAULT_CONFIG))
        fallback["_load_error"] = True
        return fallback


def compute_chain_map(phrases: list[dict]) -> dict[str, tuple[int, int]]:
    groups: dict[tuple[int, int], list[str]] = defaultdict(list)
    for p in phrases:
        sig = shortcut_signature(str(p.get("shortcut", "")))
        if sig is not None:
            groups[sig].append(str(p.get("id", "")))
    result: dict[str, tuple[int, int]] = {}
    for ids in groups.values():
        if len(ids) >= 2:
            for idx, pid in enumerate(ids, 1):
                result[pid] = (idx, len(ids))
    return result


class HotkeyNativeFilter(QAbstractNativeEventFilter):
    def __init__(self, callback: Callable[[int], None]):
        super().__init__()
        self.callback = callback

    def nativeEventFilter(self, eventType, message):  # noqa: N802
        if os.name != "nt":
            return False
        if eventType != b"windows_generic_MSG" and eventType != "windows_generic_MSG":
            return False
        try:
            msg_ptr = ctypes.cast(ctypes.c_void_p(int(message)), ctypes.POINTER(wintypes.MSG))
            msg = msg_ptr.contents
            if msg.message == WM_HOTKEY:
                self.callback(int(msg.wParam))
                return True
        except Exception:
            return False
        return False


class WindowsHotkeyManager:
    def __init__(self, app: QApplication, callback: Callable[[list[str]], None]):
        self.callback = callback
        self.routes: dict[int, list[str]] = {}
        self.available = os.name == "nt"
        self.native_filter = HotkeyNativeFilter(self._on_hotkey)
        self.user32 = None
        if self.available:
            self.user32 = ctypes.WinDLL("user32", use_last_error=True)
            self.user32.RegisterHotKey.argtypes = [
                wintypes.HWND, wintypes.INT, wintypes.UINT, wintypes.UINT,
            ]
            self.user32.RegisterHotKey.restype = wintypes.BOOL
            self.user32.UnregisterHotKey.argtypes = [wintypes.HWND, wintypes.INT]
            self.user32.UnregisterHotKey.restype = wintypes.BOOL
            app.installNativeEventFilter(self.native_filter)

    def _on_hotkey(self, hotkey_id: int) -> None:
        pids = self.routes.get(hotkey_id)
        if pids:
            self.callback(list(pids))

    def clear(self) -> None:
        if self.user32:
            for hid in list(self.routes):
                self.user32.UnregisterHotKey(None, hid)
        self.routes.clear()

    def apply(self, phrases: list[dict], paused: bool = False) -> list[str]:
        self.clear()
        if paused or not self.available or not self.user32:
            return []
        errors: list[str] = []
        grouped: dict[tuple[int, int], tuple[str, list[str]]] = {}
        for p in phrases:
            if not bool(p.get("enabled", True)):
                continue
            sc = str(p.get("shortcut", ""))
            parsed = parse_hotkey(sc)
            if not parsed:
                errors.append(sc or "(empty)")
                continue
            if parsed not in grouped:
                grouped[parsed] = (sc, [])
            grouped[parsed][1].append(str(p.get("id", "")))

        for idx, (parsed, (sc, pids)) in enumerate(grouped.items()):
            mods, vk = parsed
            ok = self.user32.RegisterHotKey(None, 1 + idx, mods | MOD_NOREPEAT, vk)
            if ok:
                self.routes[1 + idx] = pids
            else:
                errors.append(sc)
        return errors

    def close(self) -> None:
        self.clear()


class ShortcutConflictDialog(QDialog):
    CHOICE_CANCEL = 0
    CHOICE_SWAP = 1
    CHOICE_CHAIN = 2

    def __init__(
        self,
        language: str,
        new_shortcut: str,
        other_phrases: list[dict],
        old_shortcut: Optional[str] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.t = TRANSLATIONS[language]
        self.choice = self.CHOICE_CANCEL
        self.setModal(True)
        self.setMinimumWidth(420)
        self.setWindowTitle(self.t["conflict_title"])
        self.setObjectName("phraseDialog")

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(12)
        title = QLabel(self.t["conflict_title"])
        title.setObjectName("dialogTitle")
        root.addWidget(title)

        can_swap = bool(old_shortcut and len(other_phrases) == 1)
        if can_swap:
            oname = str(other_phrases[0].get("title", "")).strip() or str(other_phrases[0].get("text", ""))[:26]
            dtxt = self.t["conflict_desc_swap"].format(shortcut=new_shortcut, other=oname, old=old_shortcut)
        else:
            dtxt = self.t["conflict_desc_chain"].format(shortcut=new_shortcut, count=len(other_phrases))
        desc = QLabel(dtxt)
        desc.setObjectName("mutedText")
        desc.setWordWrap(True)
        root.addWidget(desc)

        brow = QHBoxLayout()
        brow.setSpacing(8)
        cbtn = QPushButton(self.t["cancel"])
        cbtn.setProperty("role", "secondary")
        cbtn.setMinimumHeight(34)
        cbtn.clicked.connect(self.reject)
        brow.addWidget(cbtn)
        brow.addStretch(1)

        chbtn = QPushButton(self.t["conflict_chain"])
        chbtn.setProperty("role", "secondary" if can_swap else "primary")
        chbtn.setMinimumHeight(34)
        chbtn.clicked.connect(lambda: self._pick(self.CHOICE_CHAIN))
        brow.addWidget(chbtn)

        if can_swap:
            sbtn = QPushButton(self.t["conflict_swap"].format(old=old_shortcut, new=new_shortcut))
            sbtn.setProperty("role", "primary")
            sbtn.setMinimumHeight(34)
            sbtn.clicked.connect(lambda: self._pick(self.CHOICE_SWAP))
            brow.addWidget(sbtn)
        root.addLayout(brow)

    def _pick(self, choice: int) -> None:
        self.choice = choice
        self.accept()


class PhraseDialog(QDialog):
    def __init__(self, language: str, phrase: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.t = TRANSLATIONS[language]
        self.setModal(True)
        self.setMinimumWidth(520)
        self.resize(540, 560)
        self.setWindowTitle(self.t["edit_title"] if phrase else self.t["add_title"])
        self.setObjectName("phraseDialog")

        root = QVBoxLayout(self)
        root.setContentsMargins(22, 20, 22, 18)
        root.setSpacing(10)

        tlbl = QLabel(self.t["edit_title"] if phrase else self.t["add_title"])
        tlbl.setObjectName("dialogTitle")
        root.addWidget(tlbl)

        nlbl = QLabel(self.t["phrase_name"])
        nlbl.setObjectName("fieldLabel")
        root.addWidget(nlbl)
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText(self.t["phrase_name_hint"])
        self.name_edit.setText(str(phrase.get("title", "")) if phrase else "")
        self.name_edit.setMinimumHeight(36)
        root.addWidget(self.name_edit)

        thdr = QHBoxLayout()
        mlbl = QLabel(self.t["phrase_text"])
        mlbl.setObjectName("fieldLabel")
        self.char_label = QLabel()
        self.char_label.setObjectName("mutedText")
        thdr.addWidget(mlbl)
        thdr.addStretch(1)
        thdr.addWidget(self.char_label)
        root.addLayout(thdr)

        self.message_edit = QPlainTextEdit()
        self.message_edit.setPlaceholderText(self.t["phrase_text_hint"])
        self.message_edit.setMinimumHeight(110)
        self.message_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.message_edit.setPlainText(str(phrase.get("text", "")) if phrase else "")
        self.message_edit.textChanged.connect(self._update_char_count)
        root.addWidget(self.message_edit, 1)

        # Quick variable insertion chips
        vrow = QHBoxLayout()
        vrow.setSpacing(6)
        vlbl = QLabel(self.t["vars_hint"])
        vlbl.setObjectName("mutedText")
        vrow.addWidget(vlbl)
        for token in ("{time}", "{date}", "{clip}", "{rand:gg|gl hf}", "{n}"):
            b = QPushButton(token)
            b.setProperty("role", "chip")
            b.setFixedHeight(24)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, tok=token: self._insert_var(tok))
            vrow.addWidget(b)
        vrow.addStretch(1)
        root.addLayout(vrow)

        # Chat target + Hotkey side-by-side
        row2 = QGridLayout()
        row2.setHorizontalSpacing(12)
        row2.setVerticalSpacing(5)
        ct_lbl = QLabel(self.t["chat_target_label"])
        ct_lbl.setObjectName("fieldLabel")
        hk_lbl = QLabel(self.t["phrase_shortcut"])
        hk_lbl.setObjectName("fieldLabel")

        self.chat_combo = QComboBox()
        self.chat_combo.addItem(self.t["chat_target_default"], "default")
        self.chat_combo.addItem(self.t["chat_target_all"], "all")
        self.chat_combo.addItem(self.t["chat_target_team"], "team")
        self.chat_combo.setMinimumHeight(34)
        cur_cm = str(phrase.get("chat_mode", "default")) if phrase else "default"
        idx = self.chat_combo.findData(cur_cm)
        if idx >= 0:
            self.chat_combo.setCurrentIndex(idx)

        self.shortcut_edit = KeyCaptureEdit(self.t["shortcut_hint"])
        self.shortcut_edit.setMinimumHeight(34)
        self.shortcut_edit.setText(str(phrase.get("shortcut", "")) if phrase else "")
        self.shortcut_edit.textChanged.connect(lambda v: self.keycap_preview.set_shortcut(v))

        row2.addWidget(ct_lbl, 0, 0)
        row2.addWidget(hk_lbl, 0, 1)
        row2.addWidget(self.chat_combo, 1, 0)
        row2.addWidget(self.shortcut_edit, 1, 1)
        root.addLayout(row2)

        prow = QHBoxLayout()
        self.keycap_preview = KeyCapRow(self.shortcut_edit.text())
        prow.addWidget(self.keycap_preview)
        prow.addStretch(1)
        root.addLayout(prow)

        brow = QHBoxLayout()
        brow.setSpacing(8)
        brow.addStretch(1)
        cbtn = QPushButton(self.t["cancel"])
        cbtn.setProperty("role", "secondary")
        cbtn.setMinimumHeight(36)
        cbtn.clicked.connect(self.reject)
        brow.addWidget(cbtn)
        sbtn = QPushButton(self.t["save_changes"] if phrase else self.t["add"])
        sbtn.setProperty("role", "primary")
        sbtn.setMinimumHeight(36)
        sbtn.clicked.connect(self.accept)
        brow.addWidget(sbtn)
        root.addLayout(brow)
        self._update_char_count()

    def _insert_var(self, token: str) -> None:
        self.message_edit.insertPlainText(token)
        self.message_edit.setFocus()

    def selected_chat_mode(self) -> str:
        return str(self.chat_combo.currentData() or "default")

    def _update_char_count(self) -> None:
        self.char_label.setText(self.t["char_count"].format(count=len(self.message_edit.toPlainText())))


class QuickPhraseWindow(QMainWindow):
    def __init__(self, start_minimized: bool = False):
        super().__init__()
        self.config = load_config()
        self.language = self.config.get("language", "ru")
        self.t = TRANSLATIONS[self.language]
        self.dirty = bool(self.config.pop("_load_error", False))
        self._global_paused = False
        self._force_quit = False
        self._tray_hint_shown = False
        self._filter_mode = 0  # 0=all, 1=active, 2=chains, 3=paused
        self._last_fire_ts = 0.0
        self._last_detected_exe = ""

        self._sending = False
        self._active_send_gen = 0
        self._clipboard_job_id = 0
        self._sim_gen = 0
        self._test_countdown = 0
        self._test_timer = QTimer(self)
        self._test_timer.setInterval(1000)
        self._test_timer.timeout.connect(self._tick_test_countdown)

        self._mem_timer = QTimer(self)
        self._mem_timer.setInterval(3000)
        self._mem_timer.timeout.connect(self._update_ram_label)

        self._watch_timer = QTimer(self)
        self._watch_timer.setInterval(1400)
        self._watch_timer.timeout.connect(self._poll_foreground_game)

        self._card_map: dict[str, PhraseCard] = {}
        self._profile_cards: dict[str, QFrame] = {}

        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(960, 640)
        self.resize(1120, 740)
        self._icon_path = resource_path("assets/quickphrase.ico")
        if Path(self._icon_path).exists():
            self.setWindowIcon(QIcon(self._icon_path))

        self.osd = OverlayOSD()
        self.hotkeys = WindowsHotkeyManager(QApplication.instance(), self.handle_phrase_hotkey)
        self._build_ui()
        self._setup_tray()
        self.retranslate()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        self._update_ram_label()
        self._mem_timer.start()
        if bool(self.config.get("auto_switch_profile", False)):
            self._watch_timer.start()

        if start_minimized and self._tray_available():
            self._set_background_timers(True)
        else:
            self.show()

    def tr(self, key: str) -> str:
        return self.t.get(key, key)

    def _tray_available(self) -> bool:
        return hasattr(self, "tray") and self.tray is not None and QSystemTrayIcon.isSystemTrayAvailable()

    # ── UI Layout (Reference Monochrome Tactical Architecture) ─────────────────

    def _build_ui(self) -> None:
        self.canvas = MonochromeCanvas(self)
        self.setCentralWidget(self.canvas)
        root = QVBoxLayout(self.canvas)
        root.setContentsMargins(16, 12, 16, 12)
        root.setSpacing(12)

        # Top Bar
        topbar = QHBoxLayout()
        topbar.setSpacing(10)
        self.emblem = BrandEmblem()
        topbar.addWidget(self.emblem)

        brand_lbl = QLabel(APP_NAME)
        brand_lbl.setObjectName("brandTitle")
        topbar.addWidget(brand_lbl)
        if is_process_elevated():
            adm = QLabel("ADMIN")
            adm.setObjectName("adminBadge")
            topbar.addWidget(adm)

        topbar.addStretch(1)
        self.top_tabs = TopPillTabs(["Phrases", "Profiles", "Playground", "Settings"])
        self.top_tabs.currentChanged.connect(self.switch_page)
        topbar.addWidget(self.top_tabs)
        topbar.addStretch(1)

        self.pause_btn = QPushButton()
        self.pause_btn.setProperty("role", "secondary")
        self.pause_btn.setFixedHeight(32)
        self.pause_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pause_btn.clicked.connect(self.toggle_global_pause)
        topbar.addWidget(self.pause_btn)

        self.lang_btn = QPushButton("RU")
        self.lang_btn.setProperty("role", "secondary")
        self.lang_btn.setFixedSize(46, 32)
        self.lang_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.lang_btn.clicked.connect(self.toggle_language)
        topbar.addWidget(self.lang_btn)
        root.addLayout(topbar)

        sep = QFrame()
        sep.setObjectName("separator")
        sep.setFixedHeight(1)
        root.addWidget(sep)

        # Body: Left Sidebar + Main Pages
        body = QHBoxLayout()
        body.setSpacing(14)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(208)
        sl = QVBoxLayout(sidebar)
        sl.setContentsMargins(10, 12, 10, 10)
        sl.setSpacing(3)

        self.side_phrases_hdr = QLabel()
        self.side_phrases_hdr.setObjectName("sideHeader")
        sl.addWidget(self.side_phrases_hdr)

        self.side_all = SidebarItem(indent=True)
        self.side_active = SidebarItem(indent=True)
        self.side_chains = SidebarItem(indent=True)
        self.side_paused = SidebarItem(indent=True)
        for idx, item in enumerate((self.side_all, self.side_active, self.side_chains, self.side_paused)):
            item.clicked.connect(lambda _=False, fm=idx: self._select_phrase_filter(fm))
            sl.addWidget(item)

        sl.addSpacing(8)
        sdiv = QFrame()
        sdiv.setObjectName("cardDivider")
        sdiv.setFixedHeight(1)
        sl.addWidget(sdiv)
        sl.addSpacing(6)

        self.side_profiles = SidebarItem()
        self.side_playground = SidebarItem()
        self.side_settings = SidebarItem()
        self.side_profiles.clicked.connect(lambda: self.switch_page(1))
        self.side_playground.clicked.connect(lambda: self.switch_page(2))
        self.side_settings.clicked.connect(lambda: self.switch_page(3))
        sl.addWidget(self.side_profiles)
        sl.addWidget(self.side_playground)
        sl.addWidget(self.side_settings)

        sl.addStretch(1)

        # Bottom-left Profile & Status Card (matching reference screenshot)
        prof_box = QFrame()
        prof_box.setObjectName("sidebarProfileCard")
        pl = QHBoxLayout(prof_box)
        pl.setContentsMargins(10, 9, 8, 9)
        pl.setSpacing(8)
        self.status_dot = StatusDot("ready")
        pl.addWidget(self.status_dot, 0, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignVCenter)
        pcol = QVBoxLayout()
        pcol.setSpacing(1)
        self.side_prof_name = QLabel("Valorant · All")
        self.side_prof_name.setObjectName("sideProfName")
        self.side_prof_meta = QLabel("Ready · 0 MB")
        self.side_prof_meta.setObjectName("sideProfMeta")
        pcol.addWidget(self.side_prof_name)
        pcol.addWidget(self.side_prof_meta)
        pl.addLayout(pcol, 1)

        self.side_save_btn = QPushButton("✓")
        self.side_save_btn.setProperty("role", "iconBtn")
        self.side_save_btn.setFixedSize(26, 26)
        self.side_save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.side_save_btn.clicked.connect(self.save_settings)
        pl.addWidget(self.side_save_btn)
        sl.addWidget(prof_box)
        body.addWidget(sidebar)

        self.pages = AnimatedStackedWidget()
        self.pages.setObjectName("pages")
        self.pages.addWidget(self._build_phrases_page())
        self.pages.addWidget(self._build_profiles_page())
        self.pages.addWidget(self._build_playground_page())
        self.pages.addWidget(self._build_settings_page())
        self.pages.currentChanged.connect(self._sync_nav_state)
        self._sync_nav_state(0)
        body.addWidget(self.pages, 1)
        root.addLayout(body, 1)

        self.toast = ToastBanner(self.canvas)

    def _build_phrases_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        tc = QVBoxLayout()
        tc.setSpacing(2)
        self.phrases_title_lbl = QLabel()
        self.phrases_title_lbl.setObjectName("pageTitle")
        self.phrases_sub_lbl = QLabel()
        self.phrases_sub_lbl.setObjectName("mutedText")
        tc.addWidget(self.phrases_title_lbl)
        tc.addWidget(self.phrases_sub_lbl)
        hdr.addLayout(tc, 1)

        self.add_btn = QPushButton()
        self.add_btn.setProperty("role", "primary")
        self.add_btn.setFixedHeight(34)
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(self.add_phrase)
        hdr.addWidget(self.add_btn)
        lay.addLayout(hdr)

        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.search_edit = QLineEdit()
        self.search_edit.setClearButtonEnabled(True)
        self.search_edit.setFixedHeight(34)
        self.search_edit.textChanged.connect(self.refresh_phrase_list)
        bar.addWidget(self.search_edit, 1)

        self.count_pill = QLabel()
        self.count_pill.setObjectName("countPill")
        self.count_pill.setFixedHeight(30)
        self.count_pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bar.addWidget(self.count_pill)
        lay.addLayout(bar)

        self.phrase_scroll = QScrollArea()
        self.phrase_scroll.setWidgetResizable(True)
        self.phrase_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.phrase_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.phrase_container = PhraseListContainer()
        self.phrase_container.phraseReordered.connect(self._on_phrase_dropped)
        self.phrase_layout = self.phrase_container.cards_layout
        self.phrase_scroll.setWidget(self.phrase_container)
        lay.addWidget(self.phrase_scroll, 1)
        return page

    def _build_profiles_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        tc = QVBoxLayout()
        tc.setSpacing(2)
        self.profiles_title_lbl = QLabel()
        self.profiles_title_lbl.setObjectName("pageTitle")
        self.profiles_sub_lbl = QLabel()
        self.profiles_sub_lbl.setObjectName("mutedText")
        tc.addWidget(self.profiles_title_lbl)
        tc.addWidget(self.profiles_sub_lbl)
        lay.addLayout(tc)

        grid = QGridLayout()
        grid.setSpacing(10)
        for idx, (pid, ok, sk, im, od, pd, px, exes) in enumerate(GAME_PROFILES):
            card = QFrame()
            card.setObjectName("sectionCard")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(15, 13, 15, 13)
            cl.setSpacing(8)

            top = QHBoxLayout()
            name_lbl = QLabel()
            name_lbl.setObjectName("cardHeaderTitle")
            top.addWidget(name_lbl, 1)
            dot = QLabel("●")
            dot.setObjectName("profileDot")
            top.addWidget(dot)
            cl.addLayout(top)

            info = QLabel(f"{ok}  →  Ctrl+V  →  {sk}   ·   {od}/{pd} ms")
            info.setObjectName("mutedText")
            cl.addWidget(info)

            exe_lbl = QLabel(", ".join(exes) if exes else "Manual selection")
            exe_lbl.setObjectName("sideProfMeta")
            cl.addWidget(exe_lbl)

            btn = QPushButton("Activate")
            btn.setProperty("role", "secondary")
            btn.setFixedHeight(30)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _=False, p=pid: self.apply_game_profile(p, show_toast=True))
            cl.addWidget(btn)

            card._name_lbl = name_lbl  # type: ignore[attr-defined]
            card._dot_lbl = dot  # type: ignore[attr-defined]
            card._exe_lbl = exe_lbl  # type: ignore[attr-defined]
            card._btn = btn  # type: ignore[attr-defined]
            card._exes = exes  # type: ignore[attr-defined]
            self._profile_cards[pid] = card
            grid.addWidget(card, idx // 2, idx % 2)

        lay.addLayout(grid)
        lay.addStretch(1)
        return page

    def _build_playground_page(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        tc = QVBoxLayout()
        tc.setSpacing(2)
        self.pg_title_lbl = QLabel()
        self.pg_title_lbl.setObjectName("pageTitle")
        self.pg_sub_lbl = QLabel()
        self.pg_sub_lbl.setObjectName("mutedText")
        tc.addWidget(self.pg_title_lbl)
        tc.addWidget(self.pg_sub_lbl)
        hdr.addLayout(tc, 1)

        self.pg_clear_btn = QPushButton()
        self.pg_clear_btn.setProperty("role", "secondary")
        self.pg_clear_btn.setFixedHeight(32)
        self.pg_clear_btn.clicked.connect(self._clear_playground_chat)
        hdr.addWidget(self.pg_clear_btn)

        self.pg_real_test_btn = QPushButton()
        self.pg_real_test_btn.setProperty("role", "primary")
        self.pg_real_test_btn.setFixedHeight(32)
        self.pg_real_test_btn.clicked.connect(self.start_test_send)
        hdr.addWidget(self.pg_real_test_btn)
        lay.addLayout(hdr)

        chat_box = QFrame()
        chat_box.setObjectName("sectionCard")
        cbl = QVBoxLayout(chat_box)
        cbl.setContentsMargins(14, 12, 14, 12)
        cbl.setSpacing(9)
        self.pg_pipeline = PipelineVisualizer()
        cbl.addWidget(self.pg_pipeline)

        self.pg_scroll = QScrollArea()
        self.pg_scroll.setWidgetResizable(True)
        self.pg_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.pg_feed_widget = QWidget()
        self.pg_feed_widget.setObjectName("transparentContainer")
        self.pg_feed = QVBoxLayout(self.pg_feed_widget)
        self.pg_feed.setContentsMargins(2, 2, 2, 2)
        self.pg_feed.setSpacing(6)
        self.pg_feed.addStretch(1)
        self.pg_scroll.setWidget(self.pg_feed_widget)
        cbl.addWidget(self.pg_scroll, 1)
        lay.addWidget(chat_box, 1)

        tbox = QFrame()
        tbox.setObjectName("sectionCard")
        tbl = QVBoxLayout(tbox)
        tbl.setContentsMargins(14, 10, 14, 10)
        tbl.setSpacing(7)
        self.pg_triggers_lbl = QLabel()
        self.pg_triggers_lbl.setObjectName("cardHeaderTitle")
        tbl.addWidget(self.pg_triggers_lbl)

        tscroll = QScrollArea()
        tscroll.setWidgetResizable(True)
        tscroll.setFrameShape(QFrame.Shape.NoFrame)
        tscroll.setFixedHeight(78)
        twrap = QWidget()
        twrap.setObjectName("transparentContainer")
        self.pg_triggers_grid = QGridLayout(twrap)
        self.pg_triggers_grid.setContentsMargins(0, 0, 0, 0)
        self.pg_triggers_grid.setSpacing(6)
        tscroll.setWidget(twrap)
        tbl.addWidget(tscroll)
        lay.addWidget(tbox)
        return page

    def _build_settings_page(self) -> QWidget:
        page = QWidget()
        outer = QVBoxLayout(page)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(10)

        hdr = QHBoxLayout()
        tc = QVBoxLayout()
        tc.setSpacing(2)
        self.settings_title_lbl = QLabel()
        self.settings_title_lbl.setObjectName("pageTitle")
        self.settings_sub_lbl = QLabel()
        self.settings_sub_lbl.setObjectName("mutedText")
        tc.addWidget(self.settings_title_lbl)
        tc.addWidget(self.settings_sub_lbl)
        hdr.addLayout(tc, 1)

        self.reset_btn = QPushButton()
        self.reset_btn.setProperty("role", "secondary")
        self.reset_btn.setFixedHeight(32)
        self.reset_btn.clicked.connect(self.reset_settings)
        hdr.addWidget(self.reset_btn)

        self.save_btn = QPushButton()
        self.save_btn.setProperty("role", "primary")
        self.save_btn.setFixedHeight(32)
        self.save_btn.clicked.connect(self.save_settings)
        hdr.addWidget(self.save_btn)
        outer.addLayout(hdr)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        wrap = QWidget()
        wrap.setObjectName("transparentContainer")
        grid = QGridLayout(wrap)
        grid.setContentsMargins(0, 2, 6, 8)
        grid.setSpacing(12)

        # Card 1 (Top-Left): Input & Delivery
        self.card_kb = SectionCard(has_master_toggle=True, master_checked=not self._global_paused)
        self.card_kb.masterToggled.connect(self._on_master_hotkey_toggled)

        self.lbl_profile = QLabel()
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(148)
        for pid, *_ in GAME_PROFILES:
            self.profile_combo.addItem(pid, pid)
        self.profile_combo.activated.connect(
            lambda i: self.apply_game_profile(str(self.profile_combo.itemData(i)), show_toast=True)
        )
        self.card_kb.add_row_widget(self.lbl_profile, self.profile_combo)

        self.lbl_open_key = QLabel()
        self.open_chat_edit = KeyCaptureEdit()
        self.open_chat_edit.setFixedWidth(148)
        self.open_chat_edit.setText(self.config.get("open_chat", "Shift+Enter"))
        self.open_chat_edit.textChanged.connect(lambda v: self._set_cfg("open_chat", v))
        self.card_kb.add_row_widget(self.lbl_open_key, self.open_chat_edit)

        self.lbl_send_key = QLabel()
        self.send_message_edit = KeyCaptureEdit()
        self.send_message_edit.setFixedWidth(148)
        self.send_message_edit.setText(self.config.get("send_message", "Enter"))
        self.send_message_edit.textChanged.connect(lambda v: self._set_cfg("send_message", v))
        self.card_kb.add_row_widget(self.lbl_send_key, self.send_message_edit)

        self.lbl_input_mode = QLabel()
        self.input_mode_combo = QComboBox()
        self.input_mode_combo.setMinimumWidth(148)
        for mk in INPUT_MODES:
            self.input_mode_combo.addItem(mk, mk)
        self.input_mode_combo.setCurrentIndex(max(0, self.input_mode_combo.findData(self.config.get("input_mode", "hybrid"))))
        self.input_mode_combo.activated.connect(lambda i: self._set_cfg("input_mode", str(self.input_mode_combo.itemData(i))))
        self.card_kb.add_row_widget(self.lbl_input_mode, self.input_mode_combo)

        self.lbl_delivery = QLabel()
        self.delivery_combo = QComboBox()
        self.delivery_combo.setMinimumWidth(148)
        self.delivery_combo.addItem("paste", "paste")
        self.delivery_combo.addItem("typewriter", "typewriter")
        self.delivery_combo.setCurrentIndex(max(0, self.delivery_combo.findData(self.config.get("delivery_mode", "paste"))))
        self.delivery_combo.activated.connect(lambda i: self._set_cfg("delivery_mode", str(self.delivery_combo.itemData(i))))
        self.card_kb.add_row_widget(self.lbl_delivery, self.delivery_combo)

        self.lbl_prefix = QLabel()
        self.chat_prefix_edit = QLineEdit()
        self.chat_prefix_edit.setFixedWidth(148)
        self.chat_prefix_edit.setText(self.config.get("chat_prefix", ""))
        self.chat_prefix_edit.textChanged.connect(lambda v: self._set_cfg("chat_prefix", v))
        self.card_kb.add_row_widget(self.lbl_prefix, self.chat_prefix_edit)

        self.char_delay_slider = SliderControl("Typewriter Delay", 0, 30, int(self.config.get("typewriter_delay_ms", 8)), step=1)
        self.char_delay_slider.valueChanged.connect(lambda v: self._set_cfg("typewriter_delay_ms", v))
        self.card_kb.body.addWidget(self.char_delay_slider)
        grid.addWidget(self.card_kb, 0, 0)

        # Card 2 (Top-Right): Overlay & Feedback
        self.card_osd = SectionCard(has_master_toggle=True, master_checked=bool(self.config.get("osd_enabled", True)))
        self.card_osd.masterToggled.connect(lambda c: self._set_cfg("osd_enabled", c))

        self.lbl_osd_pos = QLabel()
        self.osd_pos_combo = QComboBox()
        self.osd_pos_combo.setMinimumWidth(148)
        for pos in OSD_POSITIONS:
            self.osd_pos_combo.addItem(pos, pos)
        self.osd_pos_combo.setCurrentIndex(max(0, self.osd_pos_combo.findData(self.config.get("osd_position", "top_right"))))
        self.osd_pos_combo.activated.connect(lambda i: self._set_cfg("osd_position", str(self.osd_pos_combo.itemData(i))))
        self.card_osd.add_row_widget(self.lbl_osd_pos, self.osd_pos_combo)

        self.osd_dur_slider = SliderControl("OSD Duration", 600, 3000, int(self.config.get("osd_duration_ms", 1400)), step=100)
        self.osd_dur_slider.valueChanged.connect(lambda v: self._set_cfg("osd_duration_ms", v))
        self.card_osd.body.addWidget(self.osd_dur_slider)

        self.osd_op_slider = SliderControl("OSD Opacity", 50, 100, int(self.config.get("osd_opacity", 92)), step=5, suffix="%")
        self.osd_op_slider.valueChanged.connect(lambda v: self._set_cfg("osd_opacity", v))
        self.card_osd.body.addWidget(self.osd_op_slider)

        self.lbl_sound = QLabel()
        self.sound_toggle = ToggleSwitch(bool(self.config.get("sound_enabled", False)))
        self.sound_toggle.toggled.connect(lambda c: self._set_cfg("sound_enabled", c))
        self.card_osd.add_row_widget(self.lbl_sound, self.sound_toggle)

        self.lbl_restore_clip = QLabel()
        self.restore_clip_toggle = ToggleSwitch(bool(self.config.get("restore_clipboard", True)))
        self.restore_clip_toggle.toggled.connect(lambda c: self._set_cfg("restore_clipboard", c))
        self.card_osd.add_row_widget(self.lbl_restore_clip, self.restore_clip_toggle)
        grid.addWidget(self.card_osd, 0, 1)

        # Card 3 (Bottom-Left): Timings & Chains
        self.card_timing = SectionCard()
        self.open_delay_slider = SliderControl("Chat Open Delay", 0, 1000, int(self.config.get("open_delay_ms", 170)), step=10)
        self.paste_delay_slider = SliderControl("Post-Paste Delay", 0, 1000, int(self.config.get("paste_delay_ms", 180)), step=10)
        self.chain_delay_slider = SliderControl("Chain Interval", 60, 2000, int(self.config.get("chain_delay_ms", 280)), step=20)
        self.cooldown_slider = SliderControl("Trigger Cooldown", 0, 2000, int(self.config.get("cooldown_ms", 250)), step=50)
        self.open_delay_slider.valueChanged.connect(lambda v: self._set_cfg("open_delay_ms", v))
        self.paste_delay_slider.valueChanged.connect(lambda v: self._set_cfg("paste_delay_ms", v))
        self.chain_delay_slider.valueChanged.connect(lambda v: self._set_cfg("chain_delay_ms", v))
        self.cooldown_slider.valueChanged.connect(lambda v: self._set_cfg("cooldown_ms", v))
        for s in (self.open_delay_slider, self.paste_delay_slider, self.chain_delay_slider, self.cooldown_slider):
            self.card_timing.body.addWidget(s)

        self.test_btn = QPushButton()
        self.test_btn.setProperty("role", "secondary")
        self.test_btn.setFixedHeight(30)
        self.test_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.test_btn.clicked.connect(self.start_test_send)
        self.card_timing.body.addWidget(self.test_btn)
        grid.addWidget(self.card_timing, 1, 0)

        # Card 4 (Bottom-Right): System & Profiles
        self.card_sys = SectionCard()
        self.lbl_auto_switch = QLabel()
        self.auto_switch_toggle = ToggleSwitch(bool(self.config.get("auto_switch_profile", False)))
        self.auto_switch_toggle.toggled.connect(self._on_auto_switch_toggled)
        self.card_sys.add_row_widget(self.lbl_auto_switch, self.auto_switch_toggle)

        self.lbl_autostart = QLabel()
        self.autostart_toggle = ToggleSwitch(bool(self.config.get("autostart", False)))
        self.autostart_toggle.toggled.connect(self._on_autostart_toggled)
        self.card_sys.add_row_widget(self.lbl_autostart, self.autostart_toggle)

        self.lbl_tray = QLabel()
        self.tray_toggle = ToggleSwitch(bool(self.config.get("run_in_background", True)))
        self.tray_toggle.toggled.connect(lambda c: self._set_cfg("run_in_background", c))
        self.card_sys.add_row_widget(self.lbl_tray, self.tray_toggle)

        self.lbl_lang = QLabel()
        self.lang_combo = QComboBox()
        self.lang_combo.setMinimumWidth(148)
        self.lang_combo.addItem("Русский", "ru")
        self.lang_combo.addItem("English", "en")
        self.lang_combo.setCurrentIndex(0 if self.language == "ru" else 1)
        self.lang_combo.activated.connect(lambda i: self.set_language(str(self.lang_combo.itemData(i))))
        self.card_sys.add_row_widget(self.lbl_lang, self.lang_combo)

        brow = QHBoxLayout()
        brow.setSpacing(6)
        self.open_folder_btn = QPushButton()
        self.export_btn = QPushButton()
        self.import_btn = QPushButton()
        self.open_folder_btn.clicked.connect(self.open_settings_folder)
        self.export_btn.clicked.connect(self.export_phrases)
        self.import_btn.clicked.connect(self.import_phrases)
        for b in (self.open_folder_btn, self.export_btn, self.import_btn):
            b.setProperty("role", "secondary")
            b.setFixedHeight(30)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            brow.addWidget(b)
        self.card_sys.body.addLayout(brow)
        grid.addWidget(self.card_sys, 1, 1)

        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        scroll.setWidget(wrap)
        outer.addWidget(scroll, 1)
        return page

    # ── System Tray & Background ───────────────────────────────────────────────

    def _setup_tray(self) -> None:
        self.tray: Optional[QSystemTrayIcon] = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        icon = QIcon(self._icon_path) if Path(self._icon_path).exists() else self.windowIcon()
        self.tray = QSystemTrayIcon(icon, self)
        self._tray_menu = QMenu()
        self._tray_show_act = QAction("", self)
        self._tray_show_act.triggered.connect(self.restore_from_tray)
        self._tray_pause_act = QAction("", self)
        self._tray_pause_act.triggered.connect(self.toggle_global_pause)
        self._tray_folder_act = QAction("", self)
        self._tray_folder_act.triggered.connect(self.open_settings_folder)
        self._tray_quit_act = QAction("", self)
        self._tray_quit_act.triggered.connect(self.quit_app)
        self._tray_menu.addAction(self._tray_show_act)
        self._tray_menu.addAction(self._tray_pause_act)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._tray_folder_act)
        self._tray_menu.addSeparator()
        self._tray_menu.addAction(self._tray_quit_act)
        self.tray.setContextMenu(self._tray_menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _refresh_tray_texts(self) -> None:
        if not self.tray:
            return
        self._tray_show_act.setText(self.tr("tray_show"))
        self._tray_pause_act.setText(self.tr("resume_btn" if self._global_paused else "pause_btn"))
        self._tray_folder_act.setText(self.tr("tray_open_folder"))
        self._tray_quit_act.setText(self.tr("tray_quit"))
        self.tray.setToolTip(f"{APP_NAME} — {self.tr('status_paused' if self._global_paused else 'status_ready')}")

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            if self.isVisible() and not self.isMinimized():
                self.hide_to_tray()
            else:
                self.restore_from_tray()

    def _set_background_timers(self, paused: bool) -> None:
        if paused:
            self._mem_timer.stop()
        else:
            self._mem_timer.start()
            self._update_ram_label()

    def hide_to_tray(self) -> None:
        self.hide()
        self._set_background_timers(True)
        QPixmapCache.clear()
        gc.collect()
        if self.tray and not self._tray_hint_shown:
            self._tray_hint_shown = True
            self.tray.showMessage(self.tr("tray_hidden_title"), self.tr("tray_hidden_msg"), QSystemTrayIcon.MessageIcon.Information, 2200)

    def restore_from_tray(self) -> None:
        self.showNormal()
        self.raise_()
        self.activateWindow()
        self._set_background_timers(False)

    def quit_app(self) -> None:
        self._force_quit = True
        self.close()

    # ── Navigation, Profiles & State ───────────────────────────────────────────

    def _select_phrase_filter(self, fm: int) -> None:
        self._filter_mode = fm
        self.pages.switch_with_fade(0)
        self.top_tabs.set_index(0, emit=False)
        self._sync_nav_state(0)
        self.refresh_phrase_list()

    def switch_page(self, index: int) -> None:
        idx = max(0, min(3, index))
        if idx == 2:
            self.refresh_playground_triggers()
        self.top_tabs.set_index(idx, emit=False)
        self.pages.switch_with_fade(idx)

    def _sync_nav_state(self, page_index: int) -> None:
        self.top_tabs.set_index(page_index, emit=False)
        for i, item in enumerate((self.side_all, self.side_active, self.side_chains, self.side_paused)):
            item.set_active(page_index == 0 and self._filter_mode == i)
        self.side_profiles.set_active(page_index == 1)
        self.side_playground.set_active(page_index == 2)
        self.side_settings.set_active(page_index == 3)

    def _on_master_hotkey_toggled(self, active: bool) -> None:
        if self._global_paused == (not active):
            return
        self.toggle_global_pause()

    def toggle_global_pause(self) -> None:
        self._global_paused = not self._global_paused
        if hasattr(self, "card_kb") and self.card_kb.master_switch:
            self.card_kb.master_switch.blockSignals(True)
            self.card_kb.master_switch.setChecked(not self._global_paused)
            self.card_kb.master_switch.blockSignals(False)
        self._apply_hotkeys(show_errors=False)
        self.pause_btn.setText(self.tr("resume_btn" if self._global_paused else "pause_btn"))
        self.pause_btn.setProperty("role", "primary" if self._global_paused else "secondary")
        self.pause_btn.style().unpolish(self.pause_btn)
        self.pause_btn.style().polish(self.pause_btn)
        self._refresh_tray_texts()
        self._sync_status_bar()
        self.toast.show_message(self.tr("status_paused" if self._global_paused else "status_ready"), "info", 1500)

    def _on_autostart_toggled(self, checked: bool) -> None:
        ok, err = set_autostart_enabled(checked)
        if not ok:
            self.autostart_toggle.blockSignals(True)
            self.autostart_toggle.setChecked(not checked)
            self.autostart_toggle.blockSignals(False)
            self.toast.show_message(self.tr("autostart_error").format(err=err or "error"), "error", 2800)
            return
        self.config["autostart"] = checked
        self.mark_dirty()
        self.toast.show_message(self.tr("autostart_saved" if checked else "autostart_off"), "success", 1700)

    def _on_auto_switch_toggled(self, checked: bool) -> None:
        self._set_cfg("auto_switch_profile", checked)
        if checked:
            self._watch_timer.start()
        else:
            self._watch_timer.stop()

    def _poll_foreground_game(self) -> None:
        if not bool(self.config.get("auto_switch_profile", False)) or self._sending:
            return
        exe = get_foreground_process_name()
        if not exe or exe == self._last_detected_exe:
            return
        self._last_detected_exe = exe
        for pid, ok, sk, im, od, pd, px, exes in GAME_PROFILES:
            if exe in exes and self.config.get("active_profile") != pid:
                self.apply_game_profile(pid, show_toast=False)
                if bool(self.config.get("osd_enabled", True)):
                    self.osd.show_osd(
                        "AUTO",
                        self.tr(f"profile_{pid}"),
                        position=str(self.config.get("osd_position", "top_right")),
                        duration_ms=int(self.config.get("osd_duration_ms", 1400)),
                        opacity_pct=int(self.config.get("osd_opacity", 92)),
                    )
                break

    def apply_game_profile(self, profile_id: str, show_toast: bool = True) -> None:
        prof = next((p for p in GAME_PROFILES if p[0] == profile_id), None)
        if not prof:
            return
        pid, ok, sk, im, od, pd, px, _ = prof
        self.config["active_profile"] = pid
        self.config["open_chat"] = ok
        self.config["send_message"] = sk
        self.config["input_mode"] = im
        self.config["open_delay_ms"] = od
        self.config["paste_delay_ms"] = pd
        self.config["chat_prefix"] = px

        self.open_chat_edit.setText(ok)
        self.send_message_edit.setText(sk)
        self.chat_prefix_edit.setText(px)
        self.open_delay_slider.set_value(od)
        self.paste_delay_slider.set_value(pd)
        self.profile_combo.setCurrentIndex(max(0, self.profile_combo.findData(pid)))
        self.input_mode_combo.setCurrentIndex(max(0, self.input_mode_combo.findData(im)))

        self._refresh_profile_cards()
        self._refresh_pipeline_steps()
        self.mark_dirty()
        if show_toast:
            self.toast.show_message(self.tr("profile_applied").format(name=self.tr(f"profile_{pid}")), "info")

    def _refresh_profile_cards(self) -> None:
        cur = self.config.get("active_profile", "valorant_all")
        self.side_prof_name.setText(self.tr(f"profile_{cur}"))
        for pid, card in self._profile_cards.items():
            active = pid == cur
            card._name_lbl.setText(self.tr(f"profile_{pid}"))
            card._dot_lbl.setStyleSheet(f"color: {'#f4f4f5' if active else '#2e2e36'}; font-size: 10px; background: transparent;")
            card._btn.setProperty("role", "primary" if active else "secondary")
            card._btn.setText("Active" if (active and self.language == "en") else ("Активен" if active else ("Activate" if self.language == "en" else "Выбрать")))
            card._btn.style().unpolish(card._btn)
            card._btn.style().polish(card._btn)
            exes = card._exes
            card._exe_lbl.setText(
                self.tr("profile_auto_badge").format(exe=", ".join(exes)) if exes else self.tr("profile_manual_badge")
            )

    def _set_cfg(self, key: str, value) -> None:
        if self.config.get(key) == value:
            return
        self.config[key] = value
        self.mark_dirty()
        self._refresh_pipeline_steps()

    def mark_dirty(self) -> None:
        self.dirty = True
        self._sync_status_bar()

    def _sync_status_bar(self) -> None:
        if self._sending:
            state, txt = "sending", self.tr("status_sending")
        elif self._global_paused:
            state, txt = "paused", self.tr("status_paused")
        elif not self.hotkeys.available:
            state, txt = "error", self.tr("hotkeys_unavailable")
        elif self.dirty:
            state, txt = "unsaved", self.tr("status_unsaved")
        else:
            state, txt = "ready", self.tr("status_ready")
        self.status_dot.set_state(state)
        mb = get_process_memory_mb()
        ram = self.tr("ram_label").format(mb=mb) if mb > 0 else ""
        self.side_prof_meta.setText(f"{txt} · {ram}" if ram else txt)
        self.side_save_btn.setProperty("role", "primary" if self.dirty else "iconBtn")
        self.side_save_btn.style().unpolish(self.side_save_btn)
        self.side_save_btn.style().polish(self.side_save_btn)

    def _update_ram_label(self) -> None:
        self._sync_status_bar()

    def _refresh_pipeline_steps(self) -> None:
        if not hasattr(self, "pg_pipeline"):
            return
        ok = self.config.get("open_chat", "Shift+Enter")
        sk = self.config.get("send_message", "Enter")
        od = int(self.config.get("open_delay_ms", 170))
        pd = int(self.config.get("paste_delay_ms", 180))
        deliv = "Type" if self.config.get("delivery_mode") == "typewriter" else "Ctrl+V"
        self.pg_pipeline.set_steps([
            self.tr("step_release"),
            f"{self.tr('step_open')} ({ok})",
            f"{od}ms",
            f"{self.tr('step_paste')} ({deliv})",
            f"{pd}ms",
            f"{self.tr('step_send')} ({sk})",
        ])

    def retranslate(self) -> None:
        self.t = TRANSLATIONS[self.language]
        self.top_tabs.set_items([
            self.tr("tab_phrases"), self.tr("tab_profiles"),
            self.tr("tab_playground"), self.tr("tab_settings"),
        ])
        self.pause_btn.setText(self.tr("resume_btn" if self._global_paused else "pause_btn"))
        self.lang_btn.setText("RU" if self.language == "ru" else "EN")

        self.side_phrases_hdr.setText(self.tr("side_phrases").upper())
        self.side_all.setText(self.tr("side_all"))
        self.side_active.setText(self.tr("side_active"))
        self.side_chains.setText(self.tr("side_chains"))
        self.side_paused.setText(self.tr("side_paused"))
        self.side_profiles.setText(self.tr("side_profiles"))
        self.side_playground.setText(self.tr("side_playground"))
        self.side_settings.setText(self.tr("side_settings"))

        self.phrases_title_lbl.setText(self.tr("phrases_title"))
        self.phrases_sub_lbl.setText(self.tr("phrases_sub"))
        self.add_btn.setText(self.tr("add_phrase"))
        self.search_edit.setPlaceholderText(self.tr("search"))

        self.profiles_title_lbl.setText(self.tr("profiles_title"))
        self.profiles_sub_lbl.setText(self.tr("profiles_sub"))
        self._refresh_profile_cards()

        self.pg_title_lbl.setText(self.tr("playground_title"))
        self.pg_sub_lbl.setText(self.tr("playground_sub"))
        self.pg_clear_btn.setText(self.tr("pg_clear"))
        self.pg_real_test_btn.setText(self.tr("pg_send_selected"))
        self.pg_triggers_lbl.setText(self.tr("pg_triggers_lbl"))

        self.settings_title_lbl.setText(self.tr("settings_title"))
        self.settings_sub_lbl.setText(self.tr("settings_sub"))
        self.reset_btn.setText(self.tr("reset"))
        self.save_btn.setText(self.tr("save"))

        self.card_kb.set_header(self.tr("card_kb_title"), self.tr("card_kb_sub"))
        self.card_timing.set_header(self.tr("card_timing_title"), self.tr("card_timing_sub"))
        self.card_osd.set_header(self.tr("card_osd_title"), self.tr("card_osd_sub"))
        self.card_sys.set_header(self.tr("card_sys_title"), self.tr("card_sys_sub"))

        self.lbl_profile.setText(self.tr("lbl_profile"))
        self.lbl_open_key.setText(self.tr("lbl_open_key"))
        self.lbl_send_key.setText(self.tr("lbl_send_key"))
        self.lbl_input_mode.setText(self.tr("lbl_input_mode"))
        self.lbl_delivery.setText(self.tr("lbl_delivery"))
        self.lbl_prefix.setText(self.tr("lbl_prefix"))
        self.chat_prefix_edit.setPlaceholderText(self.tr("lbl_prefix_hint"))
        self.char_delay_slider.set_label(self.tr("lbl_char_delay"))

        self.open_delay_slider.set_label(self.tr("lbl_open_delay"))
        self.paste_delay_slider.set_label(self.tr("lbl_paste_delay"))
        self.chain_delay_slider.set_label(self.tr("lbl_chain_delay"))
        self.cooldown_slider.set_label(self.tr("lbl_cooldown"))
        self.test_btn.setText(self.tr("test_send"))

        self.lbl_osd_pos.setText(self.tr("lbl_osd_pos"))
        self.osd_dur_slider.set_label(self.tr("lbl_osd_dur"))
        self.osd_op_slider.set_label(self.tr("lbl_osd_op"))
        self.lbl_sound.setText(self.tr("lbl_sound"))
        self.lbl_restore_clip.setText(self.tr("lbl_restore_clip"))

        self.lbl_auto_switch.setText(self.tr("lbl_auto_switch"))
        self.lbl_autostart.setText(self.tr("lbl_autostart"))
        self.lbl_tray.setText(self.tr("lbl_tray"))
        self.lbl_lang.setText(self.tr("lbl_lang"))
        self.open_folder_btn.setText(self.tr("open_folder"))
        self.export_btn.setText(self.tr("export_json"))
        self.import_btn.setText(self.tr("import_json"))

        for i, (pid, *_) in enumerate(GAME_PROFILES):
            self.profile_combo.setItemText(i, self.tr(f"profile_{pid}"))
        for i, mk in enumerate(INPUT_MODES):
            self.input_mode_combo.setItemText(i, self.tr(f"mode_{mk}"))
        self.delivery_combo.setItemText(0, self.tr("deliv_paste"))
        self.delivery_combo.setItemText(1, self.tr("deliv_type"))
        for i, pos in enumerate(OSD_POSITIONS):
            self.osd_pos_combo.setItemText(i, self.tr(f"osd_{pos}"))
        self.lang_combo.blockSignals(True)
        self.lang_combo.setCurrentIndex(0 if self.language == "ru" else 1)
        self.lang_combo.blockSignals(False)

        self._refresh_pipeline_steps()
        self._refresh_tray_texts()
        self._sync_status_bar()
        self.refresh_phrase_list()
        self.refresh_playground_triggers()

    def set_language(self, language: str) -> None:
        if language not in TRANSLATIONS or language == self.language:
            return
        self.language = language
        self.t = TRANSLATIONS[language]
        self.config["language"] = language
        self.mark_dirty()
        self.retranslate()

    def toggle_language(self) -> None:
        self.set_language("en" if self.language == "ru" else "ru")

    # ── Phrase List, Reorder, Chains, Swap ─────────────────────────────────────

    def refresh_phrase_list(self) -> None:
        if not hasattr(self, "phrase_layout"):
            return
        self._card_map.clear()
        while self.phrase_layout.count() > 0:
            item = self.phrase_layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()

        all_p = self.config.get("phrases", [])
        cmap = compute_chain_map(all_p)
        act = sum(1 for p in all_p if bool(p.get("enabled", True)))
        self.count_pill.setText(self.tr("phrase_count").format(active=act, total=len(all_p)))

        q = self.search_edit.text().strip().casefold() if hasattr(self, "search_edit") else ""
        can_reorder = (not q) and (self._filter_mode == 0)

        filtered = []
        for p in all_p:
            if q and q not in (str(p.get("title", "")) + " " + str(p.get("text", "")) + " " + str(p.get("shortcut", ""))).casefold():
                continue
            if self._filter_mode == 1 and not bool(p.get("enabled", True)):
                continue
            if self._filter_mode == 2 and str(p.get("id", "")) not in cmap:
                continue
            if self._filter_mode == 3 and bool(p.get("enabled", True)):
                continue
            filtered.append(p)

        if not filtered:
            empty = QFrame()
            empty.setObjectName("emptyCard")
            el = QVBoxLayout(empty)
            el.setContentsMargins(24, 38, 24, 38)
            el.setSpacing(6)
            tl = QLabel(self.tr("no_results") if (q or self._filter_mode) else self.tr("empty_title"))
            tl.setObjectName("cardHeaderTitle")
            tl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            sl = QLabel(self.tr("no_results_text") if (q or self._filter_mode) else self.tr("empty_text"))
            sl.setObjectName("mutedText")
            sl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            el.addWidget(tl)
            el.addWidget(sl)
            self.phrase_layout.addWidget(empty)
        else:
            labels = {k: self.tr(k) for k in (
                "edit", "delete", "unnamed", "drag_tip", "move_up_tip", "move_down_tip",
                "play_tip", "copy_tip", "dup_tip", "toggle_tip", "chain_tip",
                "mode_badge_all", "mode_badge_team",
            )}
            for p in filtered:
                pid = str(p.get("id", ""))
                card = PhraseCard(
                    phrase=p,
                    labels=labels,
                    on_copy=self.copy_phrase,
                    on_edit=self.edit_phrase,
                    on_delete=self.delete_phrase,
                    on_toggle=self.toggle_phrase_enabled,
                    on_play=self.play_phrase_in_playground,
                    on_duplicate=self.duplicate_phrase,
                    on_move_up=lambda x=pid: self.move_phrase_step(x, -1),
                    on_move_down=lambda x=pid: self.move_phrase_step(x, 1),
                    chain_info=cmap.get(pid),
                    can_reorder=can_reorder,
                )
                self._card_map[pid] = card
                self.phrase_layout.addWidget(card)
        self.phrase_layout.addStretch(1)
        self.phrase_layout.activate()
        self.phrase_container.updateGeometry()
        self.phrase_container.update()

    def _on_phrase_dropped(self, phrase_id: str, target_idx: int) -> None:
        phrases = self.config.get("phrases", [])
        src = next((i for i, p in enumerate(phrases) if p.get("id") == phrase_id), None)
        if src is None:
            return
        item = phrases.pop(src)
        if target_idx > src:
            target_idx -= 1
        target_idx = max(0, min(len(phrases), target_idx))
        phrases.insert(target_idx, item)
        self.mark_dirty()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        if phrase_id in self._card_map:
            self._card_map[phrase_id].flash()
        self.toast.show_message(self.tr("phrase_reordered"), "info", 1300)

    def move_phrase_step(self, phrase_id: str, delta: int) -> None:
        phrases = self.config.get("phrases", [])
        idx = next((i for i, p in enumerate(phrases) if p.get("id") == phrase_id), None)
        if idx is None:
            return
        nidx = idx + delta
        if nidx < 0 or nidx >= len(phrases):
            return
        phrases[idx], phrases[nidx] = phrases[nidx], phrases[idx]
        self.mark_dirty()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        if phrase_id in self._card_map:
            self._card_map[phrase_id].flash()

    def copy_phrase(self, phrase_id: str) -> None:
        p = next((x for x in self.config.get("phrases", []) if x.get("id") == phrase_id), None)
        if not p:
            return
        QApplication.clipboard().setText(str(p.get("text", "")))
        if phrase_id in self._card_map:
            self._card_map[phrase_id].flash()
        self.toast.show_message(self.tr("copied_toast"), "success", 1400)

    def duplicate_phrase(self, phrase_id: str) -> None:
        phrases = self.config.get("phrases", [])
        idx = next((i for i, p in enumerate(phrases) if p.get("id") == phrase_id), None)
        if idx is None:
            return
        o = phrases[idx]
        clone = {
            "id": str(uuid.uuid4()),
            "title": (str(o.get("title", "")).strip() + " (2)").strip(),
            "text": str(o.get("text", "")),
            "shortcut": str(o.get("shortcut", "")),
            "enabled": bool(o.get("enabled", True)),
            "chat_mode": str(o.get("chat_mode", "default")),
            "counter": 0,
        }
        phrases.insert(idx + 1, clone)
        self.mark_dirty()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        if clone["id"] in self._card_map:
            self._card_map[clone["id"]].flash()
        self.toast.show_message(self.tr("phrase_duplicated"), "success", 1500)

    def toggle_phrase_enabled(self, phrase_id: str, enabled: bool) -> None:
        p = next((x for x in self.config.get("phrases", []) if x.get("id") == phrase_id), None)
        if not p:
            return
        p["enabled"] = bool(enabled)
        all_p = self.config.get("phrases", [])
        act = sum(1 for x in all_p if bool(x.get("enabled", True)))
        self.count_pill.setText(self.tr("phrase_count").format(active=act, total=len(all_p)))
        self.mark_dirty()
        self._apply_hotkeys(show_errors=False)
        self.toast.show_message(self.tr("phrase_enabled" if enabled else "phrase_disabled"), "info", 1300)

    def _find_conflicting_phrases(self, shortcut: str, excluding_id: Optional[str] = None) -> list[dict]:
        sig = shortcut_signature(shortcut)
        if sig is None:
            return []
        return [
            p for p in self.config.get("phrases", [])
            if p.get("id") != excluding_id and shortcut_signature(str(p.get("shortcut", ""))) == sig
        ]

    def add_phrase(self) -> None:
        dlg = PhraseDialog(self.language, parent=self)
        cmsg = None
        while True:
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            text = dlg.message_edit.toPlainText()
            sc = dlg.shortcut_edit.text().strip()
            if not text.strip():
                QMessageBox.warning(self, APP_NAME, self.tr("missing_text"))
                continue
            if not sc:
                QMessageBox.warning(self, APP_NAME, self.tr("missing_shortcut"))
                continue
            if not parse_hotkey(sc):
                QMessageBox.warning(self, APP_NAME, self.tr("invalid_shortcut"))
                continue
            confs = self._find_conflicting_phrases(sc)
            if confs:
                cdlg = ShortcutConflictDialog(self.language, sc, confs, old_shortcut=None, parent=dlg)
                if cdlg.exec() != QDialog.DialogCode.Accepted or cdlg.choice != ShortcutConflictDialog.CHOICE_CHAIN:
                    continue
                cmsg = self.tr("phrase_chained").format(shortcut=sc)
            break

        item = {
            "id": str(uuid.uuid4()),
            "title": dlg.name_edit.text().strip(),
            "text": text,
            "shortcut": sc,
            "enabled": True,
            "chat_mode": dlg.selected_chat_mode(),
            "counter": 0,
        }
        self.config.setdefault("phrases", []).append(item)
        self.mark_dirty()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        if item["id"] in self._card_map:
            self._card_map[item["id"]].flash()
        self.toast.show_message(cmsg or self.tr("phrase_added"), "success")

    def edit_phrase(self, phrase_id: str) -> None:
        phrase = next((p for p in self.config.get("phrases", []) if p.get("id") == phrase_id), None)
        if phrase is None:
            return
        old_sc = str(phrase.get("shortcut", ""))
        dlg = PhraseDialog(self.language, phrase=phrase, parent=self)
        tmsg = self.tr("phrase_updated")
        while True:
            if dlg.exec() != QDialog.DialogCode.Accepted:
                return
            text = dlg.message_edit.toPlainText()
            sc = dlg.shortcut_edit.text().strip()
            if not text.strip():
                QMessageBox.warning(self, APP_NAME, self.tr("missing_text"))
                continue
            if not sc:
                QMessageBox.warning(self, APP_NAME, self.tr("missing_shortcut"))
                continue
            if not parse_hotkey(sc):
                QMessageBox.warning(self, APP_NAME, self.tr("invalid_shortcut"))
                continue
            confs = self._find_conflicting_phrases(sc, excluding_id=phrase_id)
            if confs:
                cdlg = ShortcutConflictDialog(self.language, sc, confs, old_shortcut=old_sc, parent=dlg)
                if cdlg.exec() != QDialog.DialogCode.Accepted:
                    continue
                if cdlg.choice == ShortcutConflictDialog.CHOICE_SWAP and len(confs) == 1:
                    confs[0]["shortcut"] = old_sc
                    tmsg = self.tr("phrase_swapped").format(a=old_sc, b=sc)
                elif cdlg.choice == ShortcutConflictDialog.CHOICE_CHAIN:
                    tmsg = self.tr("phrase_chained").format(shortcut=sc)
                else:
                    continue
            break

        phrase.update({
            "title": dlg.name_edit.text().strip(),
            "text": text,
            "shortcut": sc,
            "chat_mode": dlg.selected_chat_mode(),
        })
        self.mark_dirty()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        if phrase_id in self._card_map:
            self._card_map[phrase_id].flash()
        self.toast.show_message(tmsg, "success")

    def delete_phrase(self, phrase_id: str) -> None:
        phrase = next((p for p in self.config.get("phrases", []) if p.get("id") == phrase_id), None)
        if phrase is None:
            return
        box = QMessageBox(self)
        box.setWindowTitle(self.tr("delete_title"))
        box.setText(self.tr("delete_text"))
        box.setIcon(QMessageBox.Icon.Warning)
        box.setStandardButtons(QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Yes)
        box.button(QMessageBox.StandardButton.Yes).setText(self.tr("delete_confirm"))
        box.button(QMessageBox.StandardButton.Cancel).setText(self.tr("cancel"))
        if box.exec() != QMessageBox.StandardButton.Yes:
            return
        self.config["phrases"] = [p for p in self.config.get("phrases", []) if p.get("id") != phrase_id]
        self.mark_dirty()
        self.refresh_phrase_list()
        self._apply_hotkeys(show_errors=False)
        self.toast.show_message(self.tr("phrase_deleted"), "info")

    def _apply_hotkeys(self, show_errors: bool = True) -> None:
        errors = self.hotkeys.apply(self.config.get("phrases", []), paused=self._global_paused)
        if errors and not self._global_paused:
            if show_errors:
                QMessageBox.warning(self, APP_NAME, "\n".join(self.tr("hotkey_conflict").format(shortcut=s) for s in errors[:8]))
            self._sync_status_bar()
            self.side_prof_meta.setText(self.tr("hotkey_limit"))
            self.status_dot.set_state("error")
        else:
            self._sync_status_bar()

    # ── Playground ─────────────────────────────────────────────────────────────

    def _clear_playground_chat(self) -> None:
        while self.pg_feed.count() > 0:
            item = self.pg_feed.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self.pg_feed.addStretch(1)

    def refresh_playground_triggers(self) -> None:
        while self.pg_triggers_grid.count() > 0:
            item = self.pg_triggers_grid.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        phrases = self.config.get("phrases", [])
        if not phrases:
            lbl = QLabel(self.tr("empty_text"))
            lbl.setObjectName("mutedText")
            self.pg_triggers_grid.addWidget(lbl, 0, 0)
            return
        groups: dict[tuple[int, int], list[dict]] = {}
        order: list[tuple[int, int]] = []
        for p in phrases:
            sig = shortcut_signature(str(p.get("shortcut", "")))
            if sig is None:
                continue
            if sig not in groups:
                groups[sig] = []
                order.append(sig)
            groups[sig].append(p)
        for idx, sig in enumerate(order):
            grp = groups[sig]
            sc = str(grp[0].get("shortcut", ""))
            if len(grp) > 1:
                lbl = f"{sc}  ({len(grp)}x)"
            else:
                nm = str(grp[0].get("title", "")).strip() or str(grp[0].get("text", ""))[:16]
                lbl = f"{sc} · {nm}"
            btn = QPushButton(lbl)
            btn.setProperty("role", "chip")
            btn.setFixedHeight(30)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            ids = [str(x.get("id", "")) for x in grp]
            btn.clicked.connect(lambda _=False, plist=ids: self._simulate_chain(plist))
            self.pg_triggers_grid.addWidget(btn, idx // 3, idx % 3)

    def play_phrase_in_playground(self, phrase_id: str) -> None:
        phrase = next((p for p in self.config.get("phrases", []) if p.get("id") == phrase_id), None)
        if not phrase:
            return
        sig = shortcut_signature(str(phrase.get("shortcut", "")))
        if sig is not None:
            gids = [str(p.get("id", "")) for p in self.config.get("phrases", []) if shortcut_signature(str(p.get("shortcut", ""))) == sig]
        else:
            gids = [phrase_id]
        self.switch_page(2)
        self._simulate_chain(gids)

    def _simulate_chain(self, phrase_ids: list[str]) -> None:
        items = [next((p for p in self.config.get("phrases", []) if p.get("id") == pid), None) for pid in phrase_ids]
        items = [p for p in items if p is not None]
        if not items:
            return
        self._sim_gen += 1
        gen = self._sim_gen
        chain_delay = int(self.config.get("chain_delay_ms", 280))
        clip_now = QApplication.clipboard().text() or ""

        def run_item(idx: int) -> None:
            if gen != self._sim_gen:
                return
            if idx >= len(items):
                QTimer.singleShot(420, lambda: self.pg_pipeline.set_active_step(-1) if gen == self._sim_gen else None)
                return
            p = items[idx]
            pid = str(p.get("id", ""))
            if pid in self._card_map:
                self._card_map[pid].flash()
            ok = self._resolve_open_key(p)
            is_all = ("shift" in ok.lower()) or str(self.config.get("chat_prefix", "")).strip().startswith("/all")
            tag = "[ALL]" if is_all else "[TEAM]"
            prefix = str(self.config.get("chat_prefix", ""))
            raw_text = f"{prefix}{p.get('text', '')}" if prefix else str(p.get("text", ""))
            cnt = int(p.get("counter", 0)) + 1
            expanded, _ = expand_phrase_variables(raw_text, clipboard_text=clip_now, counter_value=cnt)

            for s, ms in ((0, 0), (1, 55), (2, 130), (3, 210), (4, 290)):
                QTimer.singleShot(ms, lambda step=s: self.pg_pipeline.set_active_step(step) if gen == self._sim_gen else None)
            QTimer.singleShot(370, lambda: self._append_sim_bubble(gen, tag, expanded, is_all, idx, len(items)))
            if idx + 1 < len(items):
                QTimer.singleShot(430 + min(chain_delay, 900), lambda: run_item(idx + 1))
            else:
                QTimer.singleShot(640, lambda: self.pg_pipeline.set_active_step(-1) if gen == self._sim_gen else None)

        run_item(0)

    def _append_sim_bubble(self, gen: int, tag: str, text: str, is_all: bool, idx: int, total: int) -> None:
        if gen != self._sim_gen:
            return
        self.pg_pipeline.set_active_step(5)
        b = ChatBubble(tag, text, is_all)
        pos = max(0, self.pg_feed.count() - 1)
        self.pg_feed.insertWidget(pos, b)
        QTimer.singleShot(30, lambda: self.pg_scroll.verticalScrollBar().setValue(self.pg_scroll.verticalScrollBar().maximum()))
        if total > 1:
            self.toast.show_message(self.tr("pg_chain_running").format(pos=idx + 1, total=total), "info", 950)

    # ── SendInput Execution (Paste or Unicode Typewriter + Variables + OSD) ────

    def _resolve_open_key(self, phrase: Optional[dict]) -> str:
        if phrase:
            cm = str(phrase.get("chat_mode", "default"))
            if cm == "all":
                return "Shift+Enter"
            if cm == "team":
                return "Enter"
        return str(self.config.get("open_chat", "Shift+Enter"))

    def start_test_send(self) -> None:
        if self._sending or self._test_timer.isActive():
            return
        self._test_countdown = 3
        self.test_btn.setEnabled(False)
        self.pg_real_test_btn.setEnabled(False)
        self.toast.show_message(self.tr("test_countdown").format(sec=3), "info", 1000)
        self._test_timer.start()

    def _tick_test_countdown(self) -> None:
        self._test_countdown -= 1
        if self._test_countdown > 0:
            self.toast.show_message(self.tr("test_countdown").format(sec=self._test_countdown), "info", 1000)
            return
        self._test_timer.stop()
        self.test_btn.setEnabled(True)
        self.pg_real_test_btn.setEnabled(True)
        fake = {"id": "__test__", "title": "Test", "text": self.tr("test_sample"), "chat_mode": "default", "counter": 0}
        self._begin_chain_send([fake], is_test=True)

    def handle_phrase_hotkey(self, phrase_ids: list[str]) -> None:
        if self._sending or self._global_paused:
            return
        cooldown_s = int(self.config.get("cooldown_ms", 250)) / 1000.0
        if time.monotonic() - self._last_fire_ts < cooldown_s:
            return
        id_set = set(phrase_ids)
        ordered = [
            p for p in self.config.get("phrases", [])
            if str(p.get("id", "")) in id_set and bool(p.get("enabled", True)) and str(p.get("text", "")).strip()
        ]
        if not ordered:
            return
        self._begin_chain_send(ordered, is_test=False)

    def _begin_chain_send(self, phrases: list[dict], is_test: bool) -> None:
        if os.name != "nt":
            self.toast.show_message(self.tr("hotkeys_unavailable"), "error")
            return
        send_key = str(self.config.get("send_message", "Enter"))
        if not parse_hotkey(send_key):
            self.toast.show_message(self.tr("invalid_shortcut"), "error")
            return

        self._sending = True
        self._last_fire_ts = time.monotonic()
        self._active_send_gen += 1
        gen = self._active_send_gen
        self._clipboard_job_id += 1
        clip_job_id = self._clipboard_job_id

        # Capture clipboard text BEFORE modifying clipboard (for {clip} variable & restore).
        try:
            orig_clip_text = QApplication.clipboard().text() or ""
        except Exception:
            orig_clip_text = ""
        snapshot = self._snapshot_clipboard() if bool(self.config.get("restore_clipboard", True)) else None

        total = len(phrases)
        chain_delay = int(self.config.get("chain_delay_ms", 280))
        prefix = str(self.config.get("chat_prefix", ""))
        mode = str(self.config.get("input_mode", "hybrid"))
        delivery = str(self.config.get("delivery_mode", "paste"))
        char_delay = int(self.config.get("typewriter_delay_ms", 8))
        open_delay = int(self.config.get("open_delay_ms", 170))
        paste_delay = int(self.config.get("paste_delay_ms", 180))

        self._sync_status_bar()
        last_expected_text = ""

        def finish_all(ok: bool) -> None:
            if gen != self._active_send_gen:
                return
            self._sending = False
            self._last_fire_ts = time.monotonic()
            QTimer.singleShot(420, lambda g=gen: self.pg_pipeline.set_active_step(-1) if g == self._active_send_gen else None)
            if ok:
                if bool(self.config.get("sound_enabled", False)):
                    play_subtle_tick("fire")
                if is_test:
                    self.toast.show_message(self.tr("test_done"), "success", 1800)
                elif total == 1:
                    nm = str(phrases[0].get("title", "")).strip() or str(phrases[0].get("text", "")).splitlines()[0][:24]
                    if bool(self.config.get("osd_enabled", True)):
                        self.osd.show_osd(
                            str(phrases[0].get("shortcut", "QP")),
                            nm,
                            position=str(self.config.get("osd_position", "top_right")),
                            duration_ms=int(self.config.get("osd_duration_ms", 1400)),
                            opacity_pct=int(self.config.get("osd_opacity", 92)),
                        )
            else:
                self.toast.show_message(self.tr("send_blocked"), "error", 3200)
            self._sync_status_bar()
            if snapshot is not None and delivery == "paste":
                QTimer.singleShot(
                    900,
                    lambda j=clip_job_id, exp=last_expected_text, snap=snapshot:
                    self._restore_clipboard_if_job_matches(j, exp, snap),
                )

        def send_index(idx: int) -> None:
            nonlocal last_expected_text
            if gen != self._active_send_gen:
                return
            if idx >= total:
                finish_all(True)
                return
            p = phrases[idx]
            pid = str(p.get("id", ""))
            if pid in self._card_map:
                self._card_map[pid].flash()
            open_key = self._resolve_open_key(p)
            if not parse_hotkey(open_key):
                finish_all(False)
                return

            raw = f"{prefix}{p.get('text', '')}" if prefix else str(p.get("text", ""))
            next_cnt = int(p.get("counter", 0)) + 1
            full_text, used_cnt = expand_phrase_variables(raw, clipboard_text=orig_clip_text, counter_value=next_cnt)
            if used_cnt and not is_test:
                p["counter"] = next_cnt
            last_expected_text = full_text

            if total > 1 and bool(self.config.get("osd_enabled", True)):
                nm = str(p.get("title", "")).strip() or str(p.get("text", "")).splitlines()[0][:20]
                self.osd.show_osd(
                    f"{idx + 1}/{total}",
                    nm,
                    position=str(self.config.get("osd_position", "top_right")),
                    duration_ms=int(self.config.get("osd_duration_ms", 1400)),
                    opacity_pct=int(self.config.get("osd_opacity", 92)),
                )

            def after_one(ok: bool) -> None:
                if gen != self._active_send_gen:
                    return
                if not ok:
                    finish_all(False)
                    return
                if idx + 1 < total:
                    QTimer.singleShot(max(60, chain_delay), lambda: send_index(idx + 1))
                else:
                    finish_all(True)

            self._pipeline_one(
                gen, open_key, send_key, full_text, mode, delivery,
                char_delay, open_delay, paste_delay, after_one, wait_mods=(idx == 0),
            )

        send_index(0)

    def _pipeline_one(
        self, gen: int, open_key: str, send_key: str, full_text: str,
        mode: str, delivery: str, char_delay: int, open_delay: int, paste_delay: int,
        on_done: Callable[[bool], None], wait_mods: bool = True,
    ) -> None:
        self.pg_pipeline.set_active_step(0)

        def proceed() -> None:
            if gen != self._active_send_gen:
                return
            held = held_modifiers()
            if held:
                release_modifiers(held, mode=mode)
            if delivery == "paste":
                try:
                    QApplication.clipboard().setText(full_text)
                except Exception:
                    pass
            self.pg_pipeline.set_active_step(1)
            open_steps = build_chord_steps(open_key, mode=mode, mod_settle_ms=45, key_hold_ms=28, mod_release_ms=28) or []

            def after_open(ok: bool) -> None:
                if gen != self._active_send_gen:
                    return
                if not ok:
                    on_done(False)
                    return
                self.pg_pipeline.set_active_step(2)
                QTimer.singleShot(max(20, open_delay), deliver_phase)

            self._run_steps(gen, open_steps, after_open)

        def deliver_phase() -> None:
            if gen != self._active_send_gen:
                return
            stray = held_modifiers()
            if stray:
                release_modifiers(stray, mode=mode)
            if delivery == "typewriter":
                self.pg_pipeline.set_active_step(3)
                t_steps = build_typewriter_steps(full_text, char_delay_ms=char_delay)
                self._run_steps(gen, t_steps, after_deliver)
                return

            try:
                cb = QApplication.clipboard()
                if cb.text() != full_text:
                    cb.setText(full_text)
            except Exception:
                pass

            def fire_paste() -> None:
                if gen != self._active_send_gen:
                    return
                self.pg_pipeline.set_active_step(3)
                self._run_steps(gen, build_paste_steps(mode=mode), after_deliver)

            QTimer.singleShot(18, fire_paste)

        def after_deliver(ok: bool) -> None:
            if gen != self._active_send_gen:
                return
            if not ok:
                on_done(False)
                return
            self.pg_pipeline.set_active_step(4)
            QTimer.singleShot(max(10, paste_delay), send_phase)

        def send_phase() -> None:
            if gen != self._active_send_gen:
                return
            self.pg_pipeline.set_active_step(5)
            send_steps = build_chord_steps(send_key, mode=mode, mod_settle_ms=35, key_hold_ms=25, mod_release_ms=25) or []
            self._run_steps(gen, send_steps, on_done)

        if wait_mods:
            deadline = time.monotonic() + 0.24

            def poll() -> None:
                if gen != self._active_send_gen:
                    return
                if held_modifiers() and time.monotonic() < deadline:
                    QTimer.singleShot(12, poll)
                else:
                    proceed()

            poll()
        else:
            proceed()

    def _run_steps(
        self, gen: int, steps: list[tuple[int, Callable[[], bool]]],
        on_finished: Callable[[bool], None], idx: int = 0, any_ok: bool = False,
    ) -> None:
        if gen != self._active_send_gen:
            return
        if idx >= len(steps):
            on_finished(any_ok)
            return
        delay_ms, action = steps[idx]
        try:
            ok = bool(action())
        except Exception:
            ok = False
        next_ok = any_ok or ok
        if idx + 1 >= len(steps):
            if delay_ms > 0:
                QTimer.singleShot(delay_ms, lambda: on_finished(next_ok))
            else:
                on_finished(next_ok)
        else:
            QTimer.singleShot(max(0, delay_ms), lambda: self._run_steps(gen, steps, on_finished, idx + 1, next_ok))

    def _snapshot_clipboard(self) -> Optional[list[tuple[str, bytes]]]:
        try:
            mime = QApplication.clipboard().mimeData()
            if mime is None:
                return []
            snap = []
            total = 0
            for fmt in mime.formats():
                raw = bytes(mime.data(fmt))
                total += len(raw)
                if total > 12 * 1024 * 1024:
                    return None
                snap.append((str(fmt), raw))
            return snap
        except Exception:
            return None

    def _restore_clipboard_if_job_matches(self, job_id: int, expected: str, snap: list[tuple[str, bytes]]) -> None:
        if job_id != self._clipboard_job_id:
            return
        cb = QApplication.clipboard()
        if cb.text() != expected:
            return
        mime = QMimeData()
        for fmt, raw in snap:
            mime.setData(fmt, QByteArray(raw))
        cb.setMimeData(mime)

    # ── Export / Import / Save / Reset ─────────────────────────────────────────

    def export_phrases(self) -> None:
        path_str, _ = QFileDialog.getSaveFileName(self, self.tr("export_json"), "quickphrase-backup.json", "JSON (*.json)")
        if not path_str:
            return
        try:
            payload = {k: self.config[k] for k in DEFAULT_CONFIG}
            Path(path_str).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            self.toast.show_message(self.tr("exported_toast"), "success")
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, str(exc))

    def import_phrases(self) -> None:
        path_str, _ = QFileDialog.getOpenFileName(self, self.tr("import_json"), "", "JSON (*.json)")
        if not path_str:
            return
        try:
            data = json.loads(Path(path_str).read_text(encoding="utf-8"))
            raw = data.get("phrases", []) if isinstance(data, dict) else (data if isinstance(data, list) else [])
            added = 0
            for item in raw:
                c = _clean_phrase_item(item)
                if c:
                    c["id"] = str(uuid.uuid4())
                    self.config.setdefault("phrases", []).append(c)
                    added += 1
            if added:
                self.mark_dirty()
                self.refresh_phrase_list()
                self.refresh_playground_triggers()
                self._apply_hotkeys(show_errors=False)
            self.toast.show_message(self.tr("imported_toast").format(count=added), "success")
        except Exception as exc:
            QMessageBox.warning(self, APP_NAME, self.tr("import_error").format(err=exc))

    def save_settings(self) -> None:
        for sk in ("open_chat", "send_message"):
            if not parse_hotkey(str(self.config.get(sk, ""))):
                QMessageBox.warning(self, APP_NAME, self.tr("invalid_shortcut"))
                return
        path = config_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            clean = {k: self.config[k] for k in DEFAULT_CONFIG}
            tmp = path.with_suffix(".json.tmp")
            tmp.write_text(json.dumps(clean, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(tmp, path)
            self.config = clean
            self.dirty = False
            self._apply_hotkeys(show_errors=True)
            self.toast.show_message(self.tr("saved"), "success")
        except Exception as exc:
            QMessageBox.critical(self, APP_NAME, f"Could not save settings:\n{exc}")

    def reset_settings(self) -> None:
        box = QMessageBox(self)
        box.setWindowTitle(self.tr("reset_title"))
        box.setText(self.tr("reset_text"))
        box.setIcon(QMessageBox.Icon.Warning)
        box.setStandardButtons(QMessageBox.StandardButton.Cancel | QMessageBox.StandardButton.Yes)
        box.button(QMessageBox.StandardButton.Yes).setText(self.tr("yes_reset"))
        box.button(QMessageBox.StandardButton.Cancel).setText(self.tr("cancel"))
        if box.exec() != QMessageBox.StandardButton.Yes:
            return
        self.config = json.loads(json.dumps(DEFAULT_CONFIG))
        self.language = "ru"
        self._filter_mode = 0
        self.search_edit.clear()
        self.apply_game_profile("valorant_all", show_toast=False)
        self.retranslate()
        self.mark_dirty()
        self._apply_hotkeys(show_errors=False)

    def open_settings_folder(self) -> None:
        folder = config_path().parent
        folder.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(folder))
        else:
            QMessageBox.information(self, APP_NAME, str(folder))

    def resizeEvent(self, event):  # noqa: N802
        super().resizeEvent(event)
        if hasattr(self, "toast"):
            self.toast.reposition()

    def closeEvent(self, event):  # noqa: N802
        if not self._force_quit and bool(self.config.get("run_in_background", True)) and self._tray_available():
            if self.dirty:
                self.save_settings()
            event.ignore()
            self.hide_to_tray()
            return
        self._active_send_gen += 1
        self._sim_gen += 1
        self._test_timer.stop()
        self._mem_timer.stop()
        self._watch_timer.stop()
        self.osd.hide()
        if self.dirty:
            self.save_settings()
            if self.dirty:
                event.ignore()
                return
        if self.tray:
            self.tray.hide()
        self.hotkeys.close()
        event.accept()
        QApplication.quit()


def resource_path(relative: str) -> str:
    base = getattr(sys, "_MEIPASS", Path(__file__).resolve().parent)
    return str(Path(base) / relative)


MONOCHROME_STYLESHEET = """
* { font-family: "Segoe UI", "Arial"; font-size: 12.5px; }
QMainWindow, QDialog#phraseDialog { background: #0a0a0c; color: #f4f4f5; }
QWidget#transparentContainer { background: transparent; }
QLabel { color: #e4e4e7; background: transparent; }
QFrame#separator, QFrame#cardDivider { background: #1d1d22; border: none; }
QLabel#brandTitle { font-size: 15px; font-weight: 700; color: #f4f4f5; letter-spacing: -0.2px; }
QLabel#adminBadge {
    font-size: 9px; font-weight: 800; color: #e4e4e7;
    background: #222228; border: 1px solid #34343e;
    border-radius: 4px; padding: 1px 5px; letter-spacing: 0.6px;
}
QLabel#pageTitle { font-size: 20px; font-weight: 700; color: #f4f4f5; letter-spacing: -0.3px; }
QLabel#dialogTitle { font-size: 18px; font-weight: 700; color: #f4f4f5; }
QLabel#cardHeaderTitle { font-size: 13.5px; font-weight: 650; color: #f4f4f5; }
QLabel#cardHeaderSub { font-size: 11.5px; color: #7e7e87; }
QLabel#rowLabel { font-size: 12px; font-weight: 500; color: #d4d4d8; }
QLabel#rowValue { font-size: 11.5px; font-weight: 600; color: #a1a1aa; }
QLabel#fieldLabel { font-size: 12px; font-weight: 600; color: #d4d4d8; }
QLabel#cardTitle { font-size: 13.5px; font-weight: 650; color: #f4f4f5; }
QLabel#mutedText { color: #7e7e87; font-size: 11.5px; }
QLabel#sideHeader { color: #5c5c64; font-size: 10px; font-weight: 700; letter-spacing: 0.8px; padding: 2px 8px; }
QLabel#sideProfName { color: #f4f4f5; font-size: 12px; font-weight: 650; }
QLabel#sideProfMeta { color: #71717a; font-size: 10.5px; }
QLabel#countPill {
    color: #d4d4d8; background: #141418;
    border: 1px solid #24242b; border-radius: 14px;
    padding: 2px 11px; font-size: 11px; font-weight: 600;
}
QFrame#sidebar {
    background: #0e0e11;
    border: 1px solid #1d1d22;
    border-radius: 12px;
}
QFrame#sidebarProfileCard {
    background: #131317;
    border: 1px solid #202026;
    border-radius: 10px;
}
QFrame#sectionCard {
    background: #111114;
    border: 1px solid #1e1e24;
    border-radius: 12px;
}
QFrame#pipelineBox {
    background: #0c0c0f;
    border: 1px solid #1c1c22;
    border-radius: 9px;
}
QFrame#emptyCard {
    background: #101013;
    border: 1px dashed #27272e;
    border-radius: 12px;
}
QStackedWidget#pages { background: transparent; }

QPushButton {
    color: #e4e4e7; background: #18181d;
    border: 1px solid #27272f; border-radius: 8px;
    padding: 5px 12px; font-weight: 600; font-size: 12px;
}
QPushButton:hover { background: #222229; border-color: #383844; }
QPushButton:pressed { background: #141418; }
QPushButton:disabled { background: #131316; color: #52525b; border-color: #1e1e24; }
QPushButton[role="primary"] {
    background: #f4f4f5; color: #09090b;
    border: 1px solid #ffffff; font-weight: 700;
}
QPushButton[role="primary"]:hover { background: #ffffff; }
QPushButton[role="secondary"] {
    background: #16161b; color: #d4d4d8;
    border: 1px solid #25252d;
}
QPushButton[role="secondary"]:hover { background: #202027; border-color: #353540; color: #ffffff; }
QPushButton[role="chip"] {
    background: #151519; color: #a1a1aa;
    border: 1px solid #23232a; border-radius: 7px;
    padding: 2px 9px; font-size: 11px; font-weight: 600;
}
QPushButton[role="chip"]:hover { background: #202027; color: #f4f4f5; border-color: #363640; }
QPushButton[role="stepBtn"] {
    background: #17171c; color: #a1a1aa;
    border: 1px solid #25252d; border-radius: 10px;
    font-size: 12px; font-weight: 700; padding: 0;
}
QPushButton[role="stepBtn"]:hover { background: #25252d; color: #f4f4f5; }
QPushButton[role="microBtn"] {
    background: transparent; color: #52525b; border: none;
    border-radius: 4px; font-size: 8px; padding: 0;
}
QPushButton[role="microBtn"]:hover { background: #23232a; color: #f4f4f5; }
QPushButton[role="iconBtn"] {
    background: #18181d; color: #a1a1aa;
    border: 1px solid #25252d; border-radius: 7px;
    font-size: 12px; padding: 0;
}
QPushButton[role="iconBtn"]:hover { background: #24242b; color: #f4f4f5; border-color: #363640; }
QPushButton[role="dangerIcon"] {
    background: #1c1517; color: #a1a1aa;
    border: 1px solid #2c2023; border-radius: 7px;
    font-size: 16px; padding: 0;
}
QPushButton[role="dangerIcon"]:hover { background: #361b1e; color: #fca5a5; border-color: #7f1d1d; }

QPushButton[role="sideMain"], QPushButton[role="sideSub"] {
    background: transparent; border: 1px solid transparent;
    color: #8e8e95; text-align: left; border-radius: 8px;
    font-size: 12.5px; font-weight: 600;
}
QPushButton[role="sideMain"] { padding-left: 10px; }
QPushButton[role="sideSub"] { padding-left: 20px; font-size: 12px; }
QPushButton[role="sideMain"]:hover, QPushButton[role="sideSub"]:hover { background: #16161b; color: #e4e4e7; }
QPushButton[active="true"] {
    background: #1c1c22; border: 1px solid #2a2a32; color: #f4f4f5;
}

QLineEdit, QPlainTextEdit {
    background: #15151a; color: #f4f4f5;
    border: 1px solid #25252d; border-radius: 8px;
    padding: 5px 10px; selection-background-color: #e4e4e7; selection-color: #09090b;
}
QLineEdit:focus, QPlainTextEdit:focus { border: 1px solid #71717a; }
QLineEdit[capturing="true"] { border: 1px solid #f4f4f5; background: #202027; color: #ffffff; }
QLineEdit::placeholder, QPlainTextEdit::placeholder { color: #52525b; }

QComboBox {
    background: #18181d; color: #e4e4e7;
    border: 1px solid #27272f; border-radius: 7px;
    padding: 4px 10px; font-size: 11.5px; font-weight: 600; min-height: 24px;
}
QComboBox:hover { border-color: #3a3a45; background: #1e1e24; }
QComboBox::drop-down { border: none; width: 18px; }
QComboBox QAbstractItemView {
    background: #16161a; color: #f4f4f5;
    border: 1px solid #2a2a32; selection-background-color: #272730;
    outline: none;
}

QSlider::groove:horizontal {
    height: 4px; background: #202026; border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #d4d4d8; border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #f4f4f5; border: 1px solid #a1a1aa;
    width: 12px; height: 12px; margin: -4px 0; border-radius: 6px;
}
QSlider::handle:horizontal:hover { background: #ffffff; }

QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 7px; margin: 2px; }
QScrollBar::handle:vertical { background: #27272e; min-height: 24px; border-radius: 3px; }
QScrollBar::handle:vertical:hover { background: #3f3f4a; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }

QMenu {
    background: #141418; color: #f4f4f5;
    border: 1px solid #27272f; border-radius: 9px; padding: 4px;
}
QMenu::item { padding: 6px 16px; border-radius: 5px; }
QMenu::item:selected { background: #222229; }
QMenu::separator { height: 1px; background: #222228; margin: 4px 6px; }
QMessageBox { background: #111114; color: #f4f4f5; }
QMessageBox QLabel { color: #f4f4f5; min-width: 240px; }
"""


def main() -> int:
    if os.name != "nt":
        print("QuickPhrase is designed for Windows 10/11.")
    start_minimized = ("--minimized" in sys.argv) or ("--background" in sys.argv)

    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName(APP_NAME)
    app.setQuitOnLastWindowClosed(False)
    app.setStyle("Fusion")
    app.setStyleSheet(MONOCHROME_STYLESHEET)
    app.setFont(QFont("Segoe UI", 9.5))
    QPixmapCache.setCacheLimit(4096)

    probe = QLocalSocket()
    probe.connectToServer(IPC_SERVER_NAME)
    if probe.waitForConnected(150):
        probe.write(b"SHOW")
        probe.flush()
        probe.waitForBytesWritten(150)
        probe.disconnectFromServer()
        return 0

    QLocalServer.removeServer(IPC_SERVER_NAME)
    server = QLocalServer(app)
    server.listen(IPC_SERVER_NAME)

    icon_path = resource_path("assets/quickphrase.ico")
    if Path(icon_path).exists():
        app.setWindowIcon(QIcon(icon_path))

    window = QuickPhraseWindow(start_minimized=start_minimized)

    def _on_new_instance() -> None:
        conn = server.nextPendingConnection()
        if conn:
            conn.readAll()
            conn.disconnectFromServer()
            window.restore_from_tray()

    server.newConnection.connect(_on_new_instance)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
