from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import (
    QEasingCurve,
    QMimeData,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QDrag,
    QFont,
    QGuiApplication,
    QKeySequence,
    QLinearGradient,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QComboBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from input_engine import shortcut_parts, vk_to_display_name

DRAG_MIME = "application/x-quickphrase-card-id"


class MonochromeCanvas(QWidget):
    """Matte obsidian canvas with subtle studio top-vignette (zero neon/AI slop)."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("central")

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = float(self.width()), float(self.height())
        bg = QLinearGradient(0, 0, 0, h)
        bg.setColorAt(0.0, QColor("#0d0d10"))
        bg.setColorAt(0.35, QColor("#0a0a0c"))
        bg.setColorAt(1.0, QColor("#08080a"))
        p.fillRect(self.rect(), bg)

        # Crisp 1px top specular hairline
        top = QLinearGradient(0, 0, w, 0)
        top.setColorAt(0.0, QColor(255, 255, 255, 0))
        top.setColorAt(0.5, QColor(255, 255, 255, 34))
        top.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.fillRect(QRectF(0, 0, w, 1.0), top)
        p.end()


class BrandEmblem(QWidget):
    """Sharp geometric 'QP' emblem inspired by precision desktop utilities."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(36, 36)

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(1, 1, 34, 34)
        bg = QLinearGradient(rect.topLeft(), rect.bottomRight())
        bg.setColorAt(0.0, QColor("#222227"))
        bg.setColorAt(1.0, QColor("#121215"))
        p.setBrush(bg)
        p.setPen(QPen(QColor("#32323a"), 1.0))
        p.drawRoundedRect(rect, 9, 9)

        p.setFont(QFont("Segoe UI", 12, QFont.Weight.ExtraBold))
        p.setPen(QColor("#f4f4f5"))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, "QP")
        p.end()


class StatusDot(QWidget):
    """Minimal monochrome/status indicator dot."""

    COLORS = {
        "ready": "#e4e4e7",
        "sending": "#ffffff",
        "paused": "#71717a",
        "unsaved": "#d4d4d8",
        "error": "#ef4444",
    }

    def __init__(self, state: str = "ready", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setFixedSize(10, 10)
        self._state = state

    def set_state(self, state: str) -> None:
        self._state = state
        self.update()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.COLORS.get(self._state, "#e4e4e7")))
        p.drawEllipse(QPointF(5, 5), 3.2, 3.2)
        p.end()


class ToggleSwitch(QAbstractButton):
    """Clean monochrome sliding pill toggle switch matching the reference UI."""

    def __init__(self, checked: bool = True, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(36, 20)
        self._pos = 1.0 if checked else 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(150)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_val)
        self.toggled.connect(self._animate)

    def _on_val(self, v) -> None:
        self._pos = float(v)
        self.update()

    def _animate(self, checked: bool) -> None:
        self._anim.stop()
        self._anim.setStartValue(self._pos)
        self._anim.setEndValue(1.0 if checked else 0.0)
        self._anim.start()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._pos
        off_c = QColor("#1b1b20")
        on_c = QColor("#36363f")
        r = int(off_c.red() + (on_c.red() - off_c.red()) * t)
        g = int(off_c.green() + (on_c.green() - off_c.green()) * t)
        b = int(off_c.blue() + (on_c.blue() - off_c.blue()) * t)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        p.setBrush(QColor(r, g, b))
        p.setPen(QPen(QColor(255, 255, 255, int(28 + 38 * t)), 1.0))
        p.drawRoundedRect(rect, 9.5, 9.5)

        d = 12.0
        x = 3.5 + t * (self.width() - d - 7.0)
        y = (self.height() - d) / 2.0
        thumb_c = QColor(int(125 + 125 * t), int(125 + 125 * t), int(132 + 120 * t))
        p.setBrush(thumb_c)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(x, y, d, d))
        p.end()


class TopPillTabs(QWidget):
    """Centered top pill bar (Phrases | Profiles | Playground | Settings)."""

    currentChanged = Signal(int)

    def __init__(self, items: list[str], parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._items = list(items)
        self._index = 0
        self._pill_pos = 0.0
        self._hover = -1
        self.setFixedHeight(36)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(190)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)

    def sizeHint(self) -> QSize:
        return QSize(max(360, len(self._items) * 108), 36)

    def set_items(self, items: list[str]) -> None:
        self._items = list(items)
        self.updateGeometry()
        self.update()

    def set_index(self, index: int, emit: bool = False, animate: bool = True) -> None:
        if not self._items:
            return
        index = max(0, min(len(self._items) - 1, index))
        if index == self._index:
            return
        self._index = index
        self._anim.stop()
        if animate:
            self._anim.setStartValue(self._pill_pos)
            self._anim.setEndValue(float(index))
            self._anim.start()
        else:
            self._pill_pos = float(index)
            self.update()
        if emit:
            self.currentChanged.emit(index)

    def _on_anim(self, v) -> None:
        self._pill_pos = float(v)
        self.update()

    def mouseMoveEvent(self, event):  # noqa: N802
        if not self._items:
            return
        sw = self.width() / len(self._items)
        idx = int(event.position().x() / max(1.0, sw))
        if idx != self._hover:
            self._hover = idx
            self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover = -1
        self.update()

    def mousePressEvent(self, event):  # noqa: N802
        if not self._items:
            return
        sw = self.width() / len(self._items)
        idx = max(0, min(len(self._items) - 1, int(event.position().x() / max(1.0, sw))))
        self.set_index(idx, emit=True)

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        n = len(self._items)
        if n == 0:
            p.end()
            return
        outer = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        p.setBrush(QColor("#111114"))
        p.setPen(QPen(QColor("#222228"), 1.0))
        p.drawRoundedRect(outer, 10, 10)

        pad = 3.0
        sw = (self.width() - pad * 2) / n
        pill = QRectF(pad + self._pill_pos * sw, pad, sw, self.height() - pad * 2)
        p.setBrush(QColor("#222229"))
        p.setPen(QPen(QColor("#34343e"), 1.0))
        p.drawRoundedRect(pill, 7.5, 7.5)

        p.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        for i, text in enumerate(self._items):
            r = QRectF(pad + i * sw, pad, sw, self.height() - pad * 2)
            if i == self._index:
                p.setPen(QColor("#f4f4f5"))
            elif i == self._hover:
                p.setPen(QColor("#d4d4d8"))
            else:
                p.setPen(QColor("#7e7e87"))
            p.drawText(r, Qt.AlignmentFlag.AlignCenter, text)
        p.end()


class SidebarItem(QPushButton):
    """Sidebar navigation item with crisp right-side dot indicator when active."""

    def __init__(self, text: str = "", indent: bool = False, parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self._active = False
        self._indent = indent
        self.setFixedHeight(34)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setProperty("role", "sideSub" if indent else "sideMain")

    def set_active(self, active: bool) -> None:
        self._active = active
        self.setProperty("active", active)
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def paintEvent(self, event):  # noqa: N802
        super().paintEvent(event)
        if self._active:
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#f4f4f5"))
            p.drawEllipse(QPointF(self.width() - 14, self.height() / 2.0), 2.5, 2.5)
            p.end()


class SliderControl(QWidget):
    """Reference-style slider with label, live value readout, and '-' / '+' steppers."""

    valueChanged = Signal(int)

    def __init__(
        self,
        label: str,
        minimum: int,
        maximum: int,
        value: int,
        step: int = 10,
        suffix: str = " ms",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self._step = step
        self._suffix = suffix

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 2, 0, 2)
        root.setSpacing(5)

        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.title_lbl = QLabel(label)
        self.title_lbl.setObjectName("rowLabel")
        self.val_lbl = QLabel(f"{value}{suffix}")
        self.val_lbl.setObjectName("rowValue")
        top.addWidget(self.title_lbl)
        top.addStretch(1)
        top.addWidget(self.val_lbl)
        root.addLayout(top)

        bar = QHBoxLayout()
        bar.setContentsMargins(0, 0, 0, 0)
        bar.setSpacing(8)
        self.minus_btn = QPushButton("−")
        self.minus_btn.setProperty("role", "stepBtn")
        self.minus_btn.setFixedSize(20, 20)
        self.minus_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.minus_btn.clicked.connect(lambda: self.set_value(self.slider.value() - self._step, emit=True))

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(minimum, maximum)
        self.slider.setSingleStep(step)
        self.slider.setPageStep(step * 2)
        self.slider.setValue(value)
        self.slider.valueChanged.connect(self._on_slider)

        self.plus_btn = QPushButton("+")
        self.plus_btn.setProperty("role", "stepBtn")
        self.plus_btn.setFixedSize(20, 20)
        self.plus_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.plus_btn.clicked.connect(lambda: self.set_value(self.slider.value() + self._step, emit=True))

        bar.addWidget(self.minus_btn)
        bar.addWidget(self.slider, 1)
        bar.addWidget(self.plus_btn)
        root.addLayout(bar)

    def set_label(self, label: str) -> None:
        self.title_lbl.setText(label)

    def value(self) -> int:
        return self.slider.value()

    def set_value(self, value: int, emit: bool = False) -> None:
        clamped = max(self.slider.minimum(), min(self.slider.maximum(), int(value)))
        if not emit:
            self.slider.blockSignals(True)
        self.slider.setValue(clamped)
        self.val_lbl.setText(f"{clamped}{self._suffix}")
        if not emit:
            self.slider.blockSignals(False)

    def _on_slider(self, value: int) -> None:
        self.val_lbl.setText(f"{value}{self._suffix}")
        self.valueChanged.emit(value)


class SectionCard(QFrame):
    """Reference-style settings card with header title, subtitle, optional master switch & body."""

    masterToggled = Signal(bool)

    def __init__(
        self,
        title: str = "",
        subtitle: str = "",
        has_master_toggle: bool = False,
        master_checked: bool = True,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.setObjectName("sectionCard")
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(16, 14, 16, 14)
        self._root.setSpacing(10)

        hdr = QHBoxLayout()
        hdr.setSpacing(10)
        tcol = QVBoxLayout()
        tcol.setSpacing(2)
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("cardHeaderTitle")
        self.sub_lbl = QLabel(subtitle)
        self.sub_lbl.setObjectName("cardHeaderSub")
        self.sub_lbl.setWordWrap(True)
        tcol.addWidget(self.title_lbl)
        tcol.addWidget(self.sub_lbl)
        hdr.addLayout(tcol, 1)

        self.master_switch: Optional[ToggleSwitch] = None
        if has_master_toggle:
            self.master_switch = ToggleSwitch(master_checked)
            self.master_switch.toggled.connect(self.masterToggled.emit)
            hdr.addWidget(self.master_switch, 0, Qt.AlignmentFlag.AlignTop)
        self._root.addLayout(hdr)

        div = QFrame()
        div.setObjectName("cardDivider")
        div.setFixedHeight(1)
        self._root.addWidget(div)

        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 2, 0, 0)
        self.body.setSpacing(10)
        self._root.addLayout(self.body)

    def set_header(self, title: str, subtitle: str) -> None:
        self.title_lbl.setText(title)
        self.sub_lbl.setText(subtitle)

    def add_row_widget(self, label_widget: QLabel, control: QWidget) -> QHBoxLayout:
        row = QHBoxLayout()
        row.setSpacing(10)
        label_widget.setObjectName("rowLabel")
        row.addWidget(label_widget, 1)
        row.addWidget(control, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.body.addLayout(row)
        return row


class KeyCapRow(QWidget):
    """Crisp monochrome keycap pills."""

    def __init__(self, shortcut: str = "", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._current_shortcut = shortcut
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(4)
        self.set_shortcut(shortcut)

    def set_shortcut(self, shortcut: str) -> None:
        self._current_shortcut = shortcut
        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        parts = shortcut_parts(shortcut)
        for i, part in enumerate(parts):
            if i > 0:
                plus = QLabel("+")
                plus.setStyleSheet("color: #52525b; font-size: 10px; font-weight: 600; background: transparent;")
                self._layout.addWidget(plus)
            cap = QLabel(part)
            cap.setAlignment(Qt.AlignmentFlag.AlignCenter)
            cap.setMinimumHeight(24)
            cap.setMinimumWidth(24)
            cap.setStyleSheet(
                """
                QLabel {
                    color: #e4e4e7;
                    background: #1a1a1f;
                    border: 1px solid #2e2e36;
                    border-bottom: 2px solid #09090b;
                    border-radius: 5px;
                    padding: 1px 7px;
                    font-size: 11px;
                    font-weight: 600;
                }
                """
            )
            self._layout.addWidget(cap)


class DragHandle(QLabel):
    """6-dot drag grip for reordering cards."""

    def __init__(self, card: PhraseCard):
        super().__init__("⋮⋮", card)
        self._card = card
        self._press_pos: Optional[QPoint] = None
        self.setFixedSize(20, 36)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setStyleSheet("color: #46464f; font-size: 13px; font-weight: 700; letter-spacing: -1px; background: transparent;")

    def enterEvent(self, event):  # noqa: N802
        self.setStyleSheet("color: #d4d4d8; font-size: 13px; font-weight: 700; letter-spacing: -1px; background: transparent;")
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self.setStyleSheet("color: #46464f; font-size: 13px; font-weight: 700; letter-spacing: -1px; background: transparent;")
        super().leaveEvent(event)

    def mousePressEvent(self, event):  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._press_pos = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):  # noqa: N802
        if self._press_pos is None or not (event.buttons() & Qt.MouseButton.LeftButton):
            return
        if (event.position().toPoint() - self._press_pos).manhattanLength() < 6:
            return
        drag = QDrag(self._card)
        mime = QMimeData()
        mime.setData(DRAG_MIME, self._card.phrase_id.encode("utf-8"))
        drag.setMimeData(mime)

        pix = self._card.grab()
        dp = QPixmap(pix.size())
        dp.fill(Qt.GlobalColor.transparent)
        painter = QPainter(dp)
        painter.setOpacity(0.88)
        painter.drawPixmap(0, 0, pix)
        painter.end()
        drag.setPixmap(dp)
        drag.setHotSpot(QPoint(24, dp.height() // 2))

        self._card.set_dragging(True)
        drag.exec(Qt.DropAction.MoveAction)
        self._card.set_dragging(False)
        self._press_pos = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseReleaseEvent(self, event):  # noqa: N802
        self._press_pos = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)


class PhraseCard(QFrame):
    """Crisp dark monochrome phrase card with drag grip, chain badge, and flash feedback."""

    def __init__(
        self,
        phrase: dict,
        labels: dict[str, str],
        on_copy: Callable[[str], None],
        on_edit: Callable[[str], None],
        on_delete: Callable[[str], None],
        on_toggle: Callable[[str, bool], None],
        on_play: Callable[[str], None],
        on_duplicate: Callable[[str], None],
        on_move_up: Callable[[str], None],
        on_move_down: Callable[[str], None],
        chain_info: Optional[tuple[int, int]] = None,
        can_reorder: bool = True,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.phrase_id = str(phrase.get("id", ""))
        self._enabled = bool(phrase.get("enabled", True))
        self._hover = 0.0
        self._flash = 0.0
        self._dragging = False
        self.setObjectName("phraseCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        self._hover_anim = QVariantAnimation(self)
        self._hover_anim.setDuration(140)
        self._hover_anim.valueChanged.connect(self._set_hover)

        self._flash_anim = QVariantAnimation(self)
        self._flash_anim.setDuration(480)
        self._flash_anim.setEasingCurve(QEasingCurve.Type.OutQuad)
        self._flash_anim.valueChanged.connect(self._set_flash)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 11, 13, 11)
        layout.setSpacing(9)

        self.drag_handle = DragHandle(self)
        self.drag_handle.setToolTip(labels["drag_tip"])
        self.drag_handle.setVisible(can_reorder)
        layout.addWidget(self.drag_handle)

        move_col = QVBoxLayout()
        move_col.setContentsMargins(0, 0, 0, 0)
        move_col.setSpacing(1)
        self.up_btn = QPushButton("▲")
        self.up_btn.setProperty("role", "microBtn")
        self.up_btn.setFixedSize(18, 15)
        self.up_btn.setToolTip(labels["move_up_tip"])
        self.up_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.up_btn.clicked.connect(lambda: on_move_up(self.phrase_id))
        self.down_btn = QPushButton("▼")
        self.down_btn.setProperty("role", "microBtn")
        self.down_btn.setFixedSize(18, 15)
        self.down_btn.setToolTip(labels["move_down_tip"])
        self.down_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.down_btn.clicked.connect(lambda: on_move_down(self.phrase_id))
        move_col.addWidget(self.up_btn)
        move_col.addWidget(self.down_btn)
        if can_reorder:
            layout.addLayout(move_col)

        content = QVBoxLayout()
        content.setSpacing(3)
        tline = QHBoxLayout()
        tline.setSpacing(7)

        title = str(phrase.get("title", "")).strip()
        if not title:
            title = next((ln.strip() for ln in str(phrase.get("text", "")).splitlines() if ln.strip()), "")[:40]
        if not title:
            title = labels["unnamed"]
        self.name_label = QLabel(title)
        self.name_label.setObjectName("cardTitle")
        tline.addWidget(self.name_label)

        if chain_info is not None:
            pos, total = chain_info
            cp = QLabel(f"CHAIN {pos}/{total}")
            cp.setStyleSheet(
                "color: #e4e4e7; background: #23232a; border: 1px solid #383842; "
                "border-radius: 5px; padding: 1px 6px; font-size: 9.5px; font-weight: 700; letter-spacing: 0.4px;"
            )
            cp.setToolTip(labels["chain_tip"].format(pos=pos, total=total))
            tline.addWidget(cp)

        cm = str(phrase.get("chat_mode", "default"))
        if cm in ("all", "team"):
            mt = labels["mode_badge_all"] if cm == "all" else labels["mode_badge_team"]
            mp = QLabel(mt)
            mp.setStyleSheet(
                "color: #a1a1aa; background: #19191e; border: 1px solid #2b2b33; "
                "border-radius: 5px; padding: 1px 6px; font-size: 9.5px; font-weight: 700;"
            )
            tline.addWidget(mp)

        uses = int(phrase.get("counter", 0))
        if uses > 0:
            ul = QLabel(f"#{uses}")
            ul.setStyleSheet("color: #63636b; font-size: 10px; font-weight: 600; background: transparent;")
            tline.addWidget(ul)

        tline.addStretch(1)
        content.addLayout(tline)

        prev = " ".join(str(phrase.get("text", "")).split())
        if len(prev) > 96:
            prev = prev[:93].rstrip() + "…"
        self.preview_label = QLabel(prev)
        self.preview_label.setObjectName("mutedText")
        self.preview_label.setWordWrap(True)
        content.addWidget(self.preview_label)
        layout.addLayout(content, 1)

        self.keycap_row = KeyCapRow(str(phrase.get("shortcut", "")))
        layout.addWidget(self.keycap_row, 0, Qt.AlignmentFlag.AlignVCenter)

        self.toggle = ToggleSwitch(self._enabled)
        self.toggle.setToolTip(labels["toggle_tip"])
        self.toggle.toggled.connect(self._on_toggled)
        layout.addWidget(self.toggle, 0, Qt.AlignmentFlag.AlignVCenter)

        self.play_button = QPushButton("▶")
        self.play_button.setProperty("role", "iconBtn")
        self.play_button.setToolTip(labels["play_tip"])
        self.play_button.setFixedSize(28, 28)
        self.play_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.play_button.clicked.connect(lambda: on_play(self.phrase_id))
        layout.addWidget(self.play_button)

        self.copy_button = QPushButton("⧉")
        self.copy_button.setProperty("role", "iconBtn")
        self.copy_button.setToolTip(labels["copy_tip"])
        self.copy_button.setFixedSize(28, 28)
        self.copy_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_button.clicked.connect(lambda: self._handle_copy(on_copy))
        layout.addWidget(self.copy_button)

        self.dup_button = QPushButton("+")
        self.dup_button.setProperty("role", "iconBtn")
        self.dup_button.setToolTip(labels["dup_tip"])
        self.dup_button.setFixedSize(28, 28)
        self.dup_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.dup_button.clicked.connect(lambda: on_duplicate(self.phrase_id))
        layout.addWidget(self.dup_button)

        self.edit_button = QPushButton(labels["edit"])
        self.edit_button.setProperty("role", "secondary")
        self.edit_button.setMinimumHeight(28)
        self.edit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.edit_button.clicked.connect(lambda: on_edit(self.phrase_id))
        layout.addWidget(self.edit_button)

        self.delete_button = QPushButton("×")
        self.delete_button.setProperty("role", "dangerIcon")
        self.delete_button.setToolTip(labels["delete"])
        self.delete_button.setFixedSize(28, 28)
        self.delete_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_button.clicked.connect(lambda: on_delete(self.phrase_id))
        layout.addWidget(self.delete_button)

        self._on_toggle_cb = on_toggle
        self._apply_enabled_visuals()

    def set_dragging(self, dragging: bool) -> None:
        self._dragging = dragging
        self.update()

    def _handle_copy(self, on_copy: Callable[[str], None]) -> None:
        on_copy(self.phrase_id)
        self.copy_button.setText("✓")
        QTimer.singleShot(900, lambda: self.copy_button.setText("⧉") if self.copy_button else None)

    def _on_toggled(self, checked: bool) -> None:
        self._enabled = checked
        self._apply_enabled_visuals()
        self._on_toggle_cb(self.phrase_id, checked)

    def _apply_enabled_visuals(self) -> None:
        self.name_label.setStyleSheet("" if self._enabled else "color: #63636b;")
        self.preview_label.setStyleSheet("" if self._enabled else "color: #46464e;")
        self.keycap_row.setEnabled(self._enabled)
        self.update()

    def flash(self) -> None:
        self._flash_anim.stop()
        self._flash_anim.setStartValue(1.0)
        self._flash_anim.setEndValue(0.0)
        self._flash_anim.start()

    def _set_hover(self, v) -> None:
        self._hover = float(v)
        self.update()

    def _set_flash(self, v) -> None:
        self._flash = float(v)
        self.update()

    def enterEvent(self, event):  # noqa: N802
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)

        if self._dragging:
            p.setBrush(QColor("#141418"))
            p.setPen(QPen(QColor("#4a4a55"), 1.0, Qt.PenStyle.DashLine))
            p.drawRoundedRect(rect, 11, 11)
            p.end()
            return

        base = 18 if self._enabled else 14
        lift = int(self._hover * 5 + self._flash * 14)
        p.setBrush(QColor(base + lift, base + lift, base + 3 + lift))
        bc = int(32 + self._hover * 20 + self._flash * 90)
        p.setPen(QPen(QColor(bc, bc, bc + 6), 1.0))
        p.drawRoundedRect(rect, 11, 11)
        p.end()


class PhraseListContainer(QWidget):
    """Drag-and-drop container with crisp white insertion indicator."""

    phraseReordered = Signal(str, int)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("transparentContainer")
        self.setAcceptDrops(True)
        self._drop_y: Optional[float] = None
        self.cards_layout = QVBoxLayout(self)
        self.cards_layout.setContentsMargins(0, 2, 6, 8)
        self.cards_layout.setSpacing(8)
        self.cards_layout.addStretch(1)

    def _card_widgets(self) -> list[PhraseCard]:
        out = []
        for i in range(self.cards_layout.count()):
            w = self.cards_layout.itemAt(i).widget()
            if isinstance(w, PhraseCard):
                out.append(w)
        return out

    def _compute_drop_slot(self, y: float) -> tuple[int, float]:
        cards = self._card_widgets()
        if not cards:
            return 0, 4.0
        for idx, card in enumerate(cards):
            if y < card.geometry().center().y():
                return idx, max(2.0, float(card.geometry().top() - 4.0))
        return len(cards), float(cards[-1].geometry().bottom() + 4.0)

    def dragEnterEvent(self, event):  # noqa: N802
        if event.mimeData().hasFormat(DRAG_MIME):
            event.acceptProposedAction()
            _, self._drop_y = self._compute_drop_slot(event.position().y())
            self.update()
        else:
            event.ignore()

    def dragMoveEvent(self, event):  # noqa: N802
        if event.mimeData().hasFormat(DRAG_MIME):
            event.acceptProposedAction()
            _, self._drop_y = self._compute_drop_slot(event.position().y())
            self.update()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):  # noqa: N802
        self._drop_y = None
        self.update()

    def dropEvent(self, event):  # noqa: N802
        self._drop_y = None
        self.update()
        if not event.mimeData().hasFormat(DRAG_MIME):
            event.ignore()
            return
        pid = bytes(event.mimeData().data(DRAG_MIME)).decode("utf-8", errors="ignore")
        idx, _ = self._compute_drop_slot(event.position().y())
        event.acceptProposedAction()
        self.phraseReordered.emit(pid, idx)

    def paintEvent(self, event):  # noqa: N802
        super().paintEvent(event)
        if self._drop_y is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = self._drop_y
        p.setPen(QPen(QColor("#e4e4e7"), 2.0))
        p.drawLine(QPointF(12, y), QPointF(self.width() - 12, y))
        p.setBrush(QColor("#ffffff"))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(8, y), 3.5, 3.5)
        p.end()


class PipelineVisualizer(QFrame):
    """Monochrome sending pipeline visualizer."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("pipelineBox")
        self._active = -1
        self._steps: list[str] = ["Release", "Open", "Wait", "Paste", "Wait", "Send"]
        self._labels: list[QLabel] = []
        self._arrows: list[QLabel] = []
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(10, 8, 10, 8)
        self._layout.setSpacing(4)
        self.set_steps(self._steps)

    def set_steps(self, steps: list[str]) -> None:
        self._steps = list(steps)
        while self._layout.count():
            item = self._layout.takeAt(0)
            w = item.widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self._labels.clear()
        self._arrows.clear()
        for i, text in enumerate(self._steps):
            if i > 0:
                arrow = QLabel("›")
                arrow.setAlignment(Qt.AlignmentFlag.AlignCenter)
                arrow.setStyleSheet("color: #3f3f46; font-size: 13px; font-weight: 700; background: transparent;")
                self._layout.addWidget(arrow)
                self._arrows.append(arrow)
            pill = QLabel(text)
            pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
            pill.setMinimumHeight(26)
            pill.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            self._layout.addWidget(pill, 1)
            self._labels.append(pill)
        self._refresh()

    def set_active_step(self, idx: int) -> None:
        self._active = idx
        self._refresh()

    def _refresh(self) -> None:
        for i, pill in enumerate(self._labels):
            if i == self._active:
                pill.setStyleSheet(
                    "QLabel { color: #09090b; background: #f4f4f5; border: 1px solid #ffffff; "
                    "border-radius: 6px; padding: 2px 6px; font-size: 10.5px; font-weight: 700; }"
                )
            elif self._active >= 0 and i < self._active:
                pill.setStyleSheet(
                    "QLabel { color: #d4d4d8; background: #23232a; border: 1px solid #383842; "
                    "border-radius: 6px; padding: 2px 6px; font-size: 10.5px; font-weight: 600; }"
                )
            else:
                pill.setStyleSheet(
                    "QLabel { color: #71717a; background: #121215; border: 1px solid #1e1e24; "
                    "border-radius: 6px; padding: 2px 6px; font-size: 10.5px; font-weight: 600; }"
                )
        for i, arrow in enumerate(self._arrows):
            lit = self._active >= 0 and i < self._active
            arrow.setStyleSheet(
                f"color: {'#d4d4d8' if lit else '#3f3f46'}; font-size: 13px; font-weight: 700; background: transparent;"
            )


class ChatBubble(QFrame):
    """Chat message bubble for Playground."""

    def __init__(self, tag: str, text: str, is_all: bool, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("chatBubble")
        bg = "#1b1b21" if is_all else "#141418"
        border = "#2f2f38" if is_all else "#222228"
        self.setStyleSheet(
            f"QFrame#chatBubble {{ background: {bg}; border: 1px solid {border}; border-radius: 9px; }}"
        )
        lay = QHBoxLayout(self)
        lay.setContentsMargins(11, 7, 11, 7)
        lay.setSpacing(8)
        t_lbl = QLabel(tag)
        t_lbl.setStyleSheet(
            f"color: {'#f4f4f5' if is_all else '#a1a1aa'}; font-size: 10.5px; font-weight: 800; background: transparent;"
        )
        msg_lbl = QLabel(text)
        msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet("color: #e4e4e7; font-size: 12px; background: transparent;")
        lay.addWidget(t_lbl, 0, Qt.AlignmentFlag.AlignTop)
        lay.addWidget(msg_lbl, 1)


class ToastBanner(QFrame):
    """In-app minimalist pill toast."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setObjectName("toastBanner")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 16, 8)
        lay.setSpacing(8)
        self._dot = QLabel("●")
        self._label = QLabel("")
        self._label.setStyleSheet("color: #f4f4f5; font-size: 12px; font-weight: 600; background: transparent;")
        lay.addWidget(self._dot)
        lay.addWidget(self._label)

        self._eff = QGraphicsOpacityEffect(self)
        self._eff.setOpacity(0.0)
        self.setGraphicsEffect(self._eff)
        self._anim = QPropertyAnimation(self._eff, b"opacity", self)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(self._on_done)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)
        self._out = False
        self.hide()

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        p.setBrush(QColor(22, 22, 27, 242))
        p.setPen(QPen(QColor("#32323c"), 1.0))
        p.drawRoundedRect(r, r.height() / 2.0, r.height() / 2.0)
        p.end()

    def show_message(self, text: str, kind: str = "info", duration_ms: int = 2100) -> None:
        dot_c = {"error": "#ef4444", "warning": "#d4d4d8", "success": "#f4f4f5"}.get(kind, "#a1a1aa")
        self._dot.setStyleSheet(f"color: {dot_c}; font-size: 8px; background: transparent;")
        self._label.setText(text)
        self.adjustSize()
        self.reposition()
        self._out = False
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setDuration(150)
        self._anim.setStartValue(self._eff.opacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._timer.start(duration_ms)

    def reposition(self) -> None:
        p = self.parentWidget()
        if not p:
            return
        self.adjustSize()
        self.move((p.width() - self.width()) // 2, max(20, p.height() - self.height() - 62))

    def _fade_out(self) -> None:
        self._out = True
        self._anim.stop()
        self._anim.setDuration(200)
        self._anim.setStartValue(self._eff.opacity())
        self._anim.setEndValue(0.0)
        self._anim.start()

    def _on_done(self) -> None:
        if self._out and self._eff.opacity() <= 0.01:
            self.hide()


class OverlayOSD(QWidget):
    """Click-through floating screen OSD for in-game phrase/profile feedback."""

    def __init__(self):
        super().__init__(
            None,
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowDoesNotAcceptFocus
            | Qt.WindowType.WindowTransparentForInput,
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 16, 8)
        lay.setSpacing(8)
        self._tag = QLabel("QP")
        self._tag.setStyleSheet(
            "color: #09090b; background: #e4e4e7; border-radius: 4px; "
            "padding: 1px 5px; font-size: 10px; font-weight: 800;"
        )
        self._text = QLabel("")
        self._text.setStyleSheet("color: #f4f4f5; font-size: 12px; font-weight: 600; background: transparent;")
        lay.addWidget(self._tag)
        lay.addWidget(self._text)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide)
        self._opacity = 0.92

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setBrush(QColor(14, 14, 18, int(235 * self._opacity)))
        p.setPen(QPen(QColor(56, 56, 66, int(230 * self._opacity)), 1.0))
        p.drawRoundedRect(r, 9, 9)
        p.end()

    def show_osd(
        self,
        tag: str,
        text: str,
        position: str = "top_right",
        duration_ms: int = 1400,
        opacity_pct: int = 92,
    ) -> None:
        self._opacity = max(0.35, min(1.0, opacity_pct / 100.0))
        self._tag.setText(tag)
        self._text.setText(text)
        self.adjustSize()
        screen = QGuiApplication.primaryScreen()
        if screen:
            geo = screen.availableGeometry()
            m = 22
            if position == "top_left":
                x, y = geo.left() + m, geo.top() + m
            elif position == "top_center":
                x, y = geo.center().x() - self.width() // 2, geo.top() + m
            elif position == "bottom_right":
                x, y = geo.right() - self.width() - m, geo.bottom() - self.height() - m
            elif position == "bottom_center":
                x, y = geo.center().x() - self.width() // 2, geo.bottom() - self.height() - m
            else:  # top_right
                x, y = geo.right() - self.width() - m, geo.top() + m
            self.move(x, y)
        self.show()
        self.raise_()
        self._timer.start(max(400, duration_ms))


class KeyCaptureEdit(QLineEdit):
    """Compact keybind pill recorder (layout-independent EN & RU)."""

    def __init__(self, placeholder: str = "None", parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText(placeholder)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumHeight(30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def focusInEvent(self, event):  # noqa: N802
        self.setProperty("capturing", True)
        self.style().unpolish(self)
        self.style().polish(self)
        super().focusInEvent(event)

    def focusOutEvent(self, event):  # noqa: N802
        self.setProperty("capturing", False)
        self.style().unpolish(self)
        self.style().polish(self)
        super().focusOutEvent(event)

    def keyPressEvent(self, event):  # noqa: N802
        key = event.key()
        if key in (Qt.Key.Key_Control, Qt.Key.Key_Shift, Qt.Key.Key_Alt, Qt.Key.Key_Meta, Qt.Key.Key_unknown):
            return
        modifiers = event.modifiers()
        pieces = []
        if modifiers & Qt.KeyboardModifier.ControlModifier:
            pieces.append("Ctrl")
        if modifiers & Qt.KeyboardModifier.AltModifier:
            pieces.append("Alt")
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            pieces.append("Shift")
        if modifiers & Qt.KeyboardModifier.MetaModifier:
            pieces.append("Win")

        key_name = ""
        native_vk = int(event.nativeVirtualKey() or 0)
        if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            key_name = "Enter"
        elif native_vk:
            mapped = vk_to_display_name(native_vk)
            if mapped:
                key_name = mapped
        if not key_name:
            key_name = QKeySequence(key).toString(QKeySequence.SequenceFormat.PortableText)
            aliases = {
                "Return": "Enter", "Esc": "Esc", "Escape": "Esc",
                "Space": "Space", "PgUp": "PageUp", "PgDown": "PageDown",
                "Del": "Delete", "Ins": "Insert", "Print": "PrintScreen",
            }
            key_name = aliases.get(key_name, key_name)
        if not key_name:
            return
        pieces.append(key_name)
        self.setText("+".join(pieces))
        self.clearFocus()


class AnimatedStackedWidget(QStackedWidget):
    """QStackedWidget with crisp subtle opacity transition."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._anim: Optional[QPropertyAnimation] = None

    def switch_with_fade(self, index: int) -> None:
        if index == self.currentIndex() or index < 0 or index >= self.count():
            return
        self.setCurrentIndex(index)
        page = self.widget(index)
        if page is None:
            return
        eff = QGraphicsOpacityEffect(page)
        eff.setOpacity(0.25)
        page.setGraphicsEffect(eff)
        if self._anim is not None:
            self._anim.stop()
        anim = QPropertyAnimation(eff, b"opacity", self)
        anim.setDuration(150)
        anim.setStartValue(0.25)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(lambda p=page, e=eff: p.setGraphicsEffect(None) if p.graphicsEffect() is e else None)
        anim.start()
        self._anim = anim
