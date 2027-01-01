# QuickPhrase 2.0

Минималистичная и быстрая утилита для Windows 10/11, которая отправляет сохранённые фразы и **цепочки фраз** в игры и чаты по глобальному сочетанию клавиш.

> **Русский** · **English below**

---

## Возможности

- **Стиль Dark Glass (в духе macOS)** — чёрные/графитовые полупрозрачные карточки, аккуратные акценты (`Графит`, `Синий`, `Valorant`, `Изумруд`), плавные анимации и минимум нагрузки.
- **Исправлен `Shift+Enter` в Valorant и других играх** — используется современный Win32 `SendInput` с аппаратными скан-кодами (`Hybrid`, `Scan code`, `Virtual key`) и ожиданием отпускания модификаторов, чтобы общий чат открывался чётко.
- **Перестановка фраз (Drag-and-Drop)** — перетаскивай карточки за иконку `⋮⋮` или двигай стрелками `▲`/`▼`.
- **Цепочки фраз на один бинд** — можно назначить несколько фраз на одну клавишу; они будут отправляться по порядку сверху вниз с настраиваемой паузой (`chain_delay_ms`).
- **Обмен биндами (`5 ↔ 6`)** — если поставить занятый бинд другой фразы, программа предложит **поменять их местами** в 1 клик или **добавить в цепочку**.
- **Индивидуальный канал чата для фразы** — `По умолчанию`, `Общий (Shift+Enter)` или `Командный (Enter)`.
- **Встроенная Песочница** — интерактивный тест чата прямо в программе (можно проверять порядок и цепочки без захода в игру).
- **Работа в фоне (трей) и автозапуск Windows** — при закрытии окно сворачивается в трей, анимации ставятся на паузу, память освобождается; есть глобальная кнопка **«Пауза биндов»**.
- **Экспорт / импорт JSON** — удобно делать резервные копии и делиться наборами фраз.
- **Облегчённая сборка** — без лишних модулей Qt (`WebEngine`, `3D`, `QML` и др.), поэтому установщик легко помещается на GitHub Releases.

## Установка и запуск (через установщик)

1. Перейди на страницу **Releases** репозитория на GitHub.
2. Скачай **`QuickPhrase-Setup.exe`** из раздела **Assets** последнего релиза.
3. Запусти `QuickPhrase-Setup.exe` (права администратора не требуются — устанавливается в `%LOCALAPPDATA%\Programs\QuickPhrase`).
4. При необходимости отметь **«Create a desktop shortcut»** для ярлыка на рабочем столе.
5. Запусти **QuickPhrase**.
   - Если Windows SmartScreen покажет предупреждение (установщик без платной цифровой подписи), нажми **«Подробнее» → «Выполнить в любом случае»**.

## Быстрая настройка для Valorant и других игр

1. Открой вкладку **Настройки → Клавиатура и чат**.
2. Нажми нужный пресет:
   - **Valorant (Общий)** — `Shift+Enter` → вставка → `Enter`
   - **Valorant (Командный)** — `Enter` → вставка → `Enter`
   - **CS2 (Общий)** — `Y` → вставка → `Enter`
   - **LoL / Dota (Общий)** — `Shift+Enter` → вставка → `Enter`
   - **Overwatch** — `Enter` → вставка → `Enter`
3. Режим ввода оставь **«Гибридный (Рекомендуется)»**. Если игра всё равно игнорирует `Shift`, попробуй **«Скан-коды (Raw Input)»**.
4. Нажми **«Сохранить настройки»**.

## Как пользоваться цепочками и обменом биндов

- **Цепочка:** создай/отредактируй фразу и введи уже занятый бинд (например, `6`) → в окне выбора нажми **«В цепочку»**. На карточках появится значок `⛓ 1/2`, `⛓ 2/2`. Перетаскивай карточки выше/ниже, чтобы изменить порядок отправки!
- **Обмен биндов:** допустим, фраза А стоит на `5`, а фраза Б — на `6`. Открой фразу А, поставь бинд `6` и нажми **«Поменять (5 ↔ 6)»** — бинды автоматически поменяются местами.
- **Песочница:** открой вкладку **Песочница** (или нажми `▶` на любой карточке), чтобы посмотреть симуляцию цепочки и задержек.

## Как включить автозапуск и фоновый режим

Вкладка **Настройки → Система и фон**:
- **Запускать вместе с Windows (свёрнуто в трей)** — программа тихо стартует в фоне при входе в систему.
- **Сворачивать в трей при закрытии окна** — крестик сворачивает окно в системный трей, бинды остаются активными. Полный выход — через меню иконки в трее → **Выход**.

## Запуск из исходников и сборка установщика

Требования: Windows 10/11, Python 3.10+, (для установщика — Inno Setup 6).

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

Сборка `.exe` и установщика:

```powershell
.\build.ps1
```

Результат:
- Приложение: `dist\QuickPhrase\QuickPhrase.exe`
- Установщик: `dist\installer\QuickPhrase-Setup.exe`

---

## Как залить установщик на GitHub (Releases)

> Не добавляй `dist\`, `build\` и `.exe` в сам git-репозиторий (они уже добавлены в `.gitignore`). Установщики публикуются через **GitHub Releases** — там лимит до 2 ГБ на файл!

1. Залей только исходный код (`app.py`, `input_engine.py`, `ui_widgets.py`, `system_utils.py`, `assets/`, `installer/`, `build.ps1`, `requirements.txt`, `README.md`, `CHANGELOG.md`).
2. Открой репозиторий на GitHub → справа нажми **Releases** → **Create a new release**.
3. В поле **Choose a tag** создай тег, например `v2.0.0`.
4. Напиши заголовок (например, `QuickPhrase 2.0.0`) и краткое описание изменений.
5. Перетащи файл `dist\installer\QuickPhrase-Setup.exe` в область **Attach binaries by dropping them here**.
6. Нажми **Publish release**.

## Где хранятся настройки

`%APPDATA%\QuickPhrase\settings.json` (обычный UTF-8 JSON).

## Важное замечание

QuickPhrase использует стандартные Windows `RegisterHotKey`, `SendInput` и буфер обмена. Программа не внедряется в процесс игры и не обходит античиты. Если игра запущена от имени администратора, Windows блокирует `SendInput` от обычных процессов.

---

# English Summary

**QuickPhrase 2.0** is a lightweight Windows 10/11 utility for firing saved phrases and **ordered phrase chains** with global hotkeys.

- **Apple-inspired dark glass UI** with drag-and-drop card reordering (`⋮⋮` handle and `▲`/`▼` buttons).
- **Fixed `Shift+Enter` for Valorant** using proper Win32 `SendInput` (`Hybrid`, `Scan code`, `Virtual key`) with modifier-release guard and layout-independent shortcut capture.
- **Phrase Chains & 1-click Shortcut Swap (`5 ↔ 6`)** when assigning an existing shortcut.
- **Interactive Playground** to preview chat output, order, and chain timing right inside the app.
- **Background tray mode**, global **Pause hotkeys**, **Windows login autostart** (`--minimized`), **single-instance guard**, and **Export/Import JSON**.
- **Lean installer** built without unused Qt modules (`WebEngine`, `3D`, `QML`, etc.) — ready for **GitHub Releases**.
