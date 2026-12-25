"""On-screen drawing of the AK820 Max board (81 keys + the side LED strip)."""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from .. import layout
from . import theme

BOUNDS = layout.content_bounds()
STRIP_HEIGHT = 26
# rotary knob centre and radius in vendor canvas units (top-right corner)
KNOB = (554.0, 58.0, 19.0)


def _q(rgb: tuple[int, int, int], alpha: int = 255) -> QColor:
    return QColor(rgb[0], rgb[1], rgb[2], alpha)


class KeyboardView(QWidget):
    """Draws the board. Editable mode emits `painted` when the mouse drags."""

    painted = Signal(int)
    hovered = Signal(int)

    def __init__(self, editable: bool = False, parent=None):
        super().__init__(parent)
        self.editable = editable
        self.colours: dict[int, tuple[int, int, int]] = {}
        self._hover: int | None = None
        self._last_painted: int | None = None
        self.setMinimumHeight(190)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor if editable else Qt.ArrowCursor)

    # -- data --------------------------------------------------------------
    def set_colours(self, colours: dict[int, tuple[int, int, int]]) -> None:
        self.colours = dict(colours)
        self.update()

    def colour_of(self, led: int) -> tuple[int, int, int] | None:
        return self.colours.get(led)

    # -- geometry ----------------------------------------------------------
    def _scale(self) -> tuple[float, float, float]:
        pad = 10.0
        w = max(1.0, self.width() - 2 * pad)
        h = max(1.0, self.height() - 2 * pad - STRIP_HEIGHT)
        bw = BOUNDS[2] - BOUNDS[0]
        bh = BOUNDS[3] - BOUNDS[1]
        s = min(w / bw, h / bh)
        ox = pad + (w - bw * s) / 2
        oy = pad + (h - bh * s) / 2
        return s, ox, oy

    def _rect_for(self, key) -> QRectF:
        s, ox, oy = self._scale()
        x, y, w, h = key.rect
        return QRectF(ox + (x - BOUNDS[0]) * s, oy + (y - BOUNDS[1]) * s, w * s, h * s)

    def _led_at(self, pos: QPointF) -> int | None:
        for key in layout.KEYS:
            if self._rect_for(key).contains(pos):
                return key.led
        s, ox, oy = self._scale()
        strip_y = oy + (BOUNDS[3] - BOUNDS[1]) * s + 8
        if strip_y <= pos.y() <= strip_y + 14:
            n = len(layout.SIDE_LEDS)
            cell = (self.width() - 2 * 10) / n
            idx = int((pos.x() - 10) // cell)
            if 0 <= idx < n:
                return layout.SIDE_LEDS[idx]
        return None

    # -- events ------------------------------------------------------------
    def mousePressEvent(self, event):
        if self.editable and event.button() == Qt.LeftButton:
            led = self._led_at(event.position())
            if led is not None:
                self._last_painted = led
                self.painted.emit(led)

    def mouseMoveEvent(self, event):
        led = self._led_at(event.position())
        if led != self._hover:
            self._hover = led
            self.hovered.emit(led) if led is not None else None
            self.update()
        if self.editable and event.buttons() & Qt.LeftButton and led is not None:
            if led != self._last_painted:
                self._last_painted = led
                self.painted.emit(led)

    def mouseReleaseEvent(self, event):
        self._last_painted = None

    def leaveEvent(self, event):
        self._hover = None
        self.update()

    # -- painting ----------------------------------------------------------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        s, ox, oy = self._scale()
        radius = max(2.0, 4.0 * s)

        # board case
        case = QRectF(ox - 8 * s, oy - 8 * s,
                      (BOUNDS[2] - BOUNDS[0]) * s + 16 * s,
                      (BOUNDS[3] - BOUNDS[1]) * s + 16 * s)
        p.setPen(QPen(QColor(theme.BORDER), 1.0))
        p.setBrush(QColor("#101419"))
        p.drawRoundedRect(case, 6 * s, 6 * s)

        # rotary knob, top right (decorative: the knob has no addressable LED)
        knob_c = QPointF(ox + (KNOB[0] - BOUNDS[0]) * s, oy + (KNOB[1] - BOUNDS[1]) * s)
        p.setBrush(QColor("#c9ced8"))
        p.setPen(QPen(QColor("#8b94a7"), 1.2))
        p.drawEllipse(knob_c, KNOB[2] * s, KNOB[2] * s)
        p.setBrush(QColor("#eef1f6"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(knob_c, KNOB[2] * s * 0.62, KNOB[2] * s * 0.62)
        p.setPen(QPen(QColor("#aeb6c4"), 1.4))
        p.drawLine(QPointF(knob_c.x(), knob_c.y() - KNOB[2] * s * 0.55),
                   QPointF(knob_c.x(), knob_c.y() - KNOB[2] * s * 0.18))

        for key in layout.KEYS:
            rect = self._rect_for(key)
            rgb = self.colours.get(key.led)
            path = QPainterPath()
            path.addRoundedRect(rect, radius, radius)

            if rgb:
                fill = _q(rgb)
                # keep a floor so a near-black colour still reads as a lit key
                if max(rgb) < 24:
                    fill = QColor(rgb[0] + 12, rgb[1] + 12, rgb[2] + 14)
                border = QColor(min(255, rgb[0] + 40), min(255, rgb[1] + 40),
                                min(255, rgb[2] + 40), 170)
            else:
                fill = QColor(theme.PANEL_2)
                border = QColor(theme.BORDER)

            if self._hover == key.led:
                border = QColor(theme.CYAN)
            p.setBrush(QBrush(fill))
            p.setPen(QPen(border, 1.6 if self._hover == key.led else 1.0))
            p.drawPath(path)

            if rect.width() > 16 and rect.height() > 13:
                label = key.label
                avail = max(6.0, rect.width() - 5)
                size = min(int(rect.height() * 0.30),
                           max(5, int(avail / (max(1, len(label)) * 0.85))))
                p.setFont(QFont(p.font().family(), size))
                if rgb and sum(rgb) > 320:
                    p.setPen(QColor(10, 12, 16, 220))
                else:
                    p.setPen(QColor(theme.TEXT) if rgb else QColor(theme.MUTED))
                text = label
                p.drawText(rect, Qt.AlignCenter, text)

        # side / edge LED strip
        strip_y = oy + (BOUNDS[3] - BOUNDS[1]) * s + 8
        n = len(layout.SIDE_LEDS)
        cell = (self.width() - 2 * 10) / n
        size = min(14.0, cell - 4)
        for i, led in enumerate(layout.SIDE_LEDS):
            x = 10 + i * cell + (cell - size) / 2
            rect = QRectF(x, strip_y, size, size)
            rgb = self.colours.get(led)
            p.setPen(QPen(QColor(theme.BORDER), 1.0))
            p.setBrush(_q(rgb) if rgb else QColor(theme.PANEL_2))
            p.drawRoundedRect(rect, 3, 3)
        p.setPen(QColor(theme.MUTED))
        p.setFont(QFont(p.font().family(), 7))
        p.drawText(QRectF(10, strip_y + size + 1, self.width() - 20, 12),
                   Qt.AlignLeft, "side / edge LEDs")
        p.end()
