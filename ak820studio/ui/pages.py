"""The three pages: Dashboard, Lighting (effects + per-key), About."""
from __future__ import annotations

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QProgressBar, QPushButton, QSizePolicy, QSlider, QTabWidget,
    QTextEdit, QVBoxLayout, QWidget,
)

from .. import layout, preview, protocol as P
from . import theme
from .keyboard_view import KeyboardView

VERSION = "1.0"


def card(title: str) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("Card")
    outer = QVBoxLayout(frame)
    outer.setContentsMargins(16, 14, 16, 16)
    outer.setSpacing(10)
    label = QLabel(title.upper())
    label.setObjectName("CardTitle")
    outer.addWidget(label)
    return frame, outer


class DashboardPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)

        head = QHBoxLayout()
        title = QLabel("Dashboard")
        title.setObjectName("Hero")
        head.addWidget(title)
        head.addStretch(1)
        self.scan_btn = QPushButton("Scan again")
        self.scan_btn.clicked.connect(win.scan)
        head.addWidget(self.scan_btn)
        root.addLayout(head)

        # device card
        dev_card, dev = card("Keyboard")
        self.device_name = QLabel("Looking for a keyboard...")
        self.device_name.setStyleSheet("font-size:18px;font-weight:700;")
        self.device_detail = QLabel("")
        self.device_detail.setObjectName("Muted")
        self.device_detail.setWordWrap(True)
        self.device_ids = QLabel("")
        self.device_ids.setObjectName("Mono")
        dev.addWidget(self.device_name)
        dev.addWidget(self.device_detail)
        dev.addWidget(self.device_ids)

        row = QHBoxLayout()
        self.connect_btn = QPushButton("Connect")
        self.connect_btn.setObjectName("Primary")
        self.connect_btn.clicked.connect(win.connect)
        self.disconnect_btn = QPushButton("Disconnect")
        self.disconnect_btn.setObjectName("Danger")
        self.disconnect_btn.clicked.connect(win.disconnect)
        self.dry_run = QCheckBox("Dry run (print packets, send nothing)")
        self.dry_run.toggled.connect(win.set_dry_run)
        self.dry_run.toggled.connect(lambda _=False: self.update_buttons())
        row.addWidget(self.connect_btn)
        row.addWidget(self.disconnect_btn)
        row.addSpacing(8)
        row.addWidget(self.dry_run)
        row.addStretch(1)
        dev.addLayout(row)
        root.addWidget(dev_card)

        # battery + last applied side by side
        mid = QHBoxLayout()
        mid.setSpacing(14)

        bat_card, bat = card("Battery")
        self.battery_value = QLabel("--")
        self.battery_value.setObjectName("Hero")
        self.battery_state = QLabel("not read yet")
        self.battery_state.setObjectName("Muted")
        self.battery_bar = QProgressBar()
        self.battery_bar.setRange(0, 100)
        self.battery_bar.setValue(0)
        self.battery_bar.setTextVisible(False)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(win.refresh_battery)
        bat.addWidget(self.battery_value)
        bat.addWidget(self.battery_bar)
        bat.addWidget(self.battery_state)
        bat.addWidget(self.refresh_btn, 0, Qt.AlignLeft)
        mid.addWidget(bat_card, 1)

        prof_card, pf = card("Profiles")
        prow = QHBoxLayout()
        self.profile_combo = QComboBox()
        self.profile_combo.setMinimumWidth(140)
        load_btn = QPushButton("Load")
        load_btn.clicked.connect(self.load_profile)
        delete_btn = QPushButton("Delete")
        delete_btn.setObjectName("Danger")
        delete_btn.clicked.connect(self.delete_profile)
        prow.addWidget(self.profile_combo, 1)
        prow.addWidget(load_btn)
        prow.addWidget(delete_btn)
        pf.addLayout(prow)
        prow2 = QHBoxLayout()
        self.profile_name = QLineEdit()
        self.profile_name.setPlaceholderText("new profile name")
        save_btn = QPushButton("Save")
        save_btn.clicked.connect(self.save_profile)
        prow2.addWidget(self.profile_name, 1)
        prow2.addWidget(save_btn)
        pf.addLayout(prow2)
        self.last_mode = QLabel("Last applied: nothing yet")
        self.last_mode.setWordWrap(True)
        self.last_extra = QLabel("")
        self.last_extra.setObjectName("Muted")
        pf.addWidget(self.last_mode)
        pf.addWidget(self.last_extra)
        mid.addWidget(prof_card, 1)
        root.addLayout(mid)

        # safety card
        safe_card, sf = card("Safety")
        text = QLabel(
            "Only packets confirmed on real AK820 Max hardware are sent: lighting effects, "
            "stored per-key colours, live frames and the battery query. The app never sends a "
            "firmware update, a factory reset, or a macro upload.\n\n"
            "Magnetic-switch (HE) boards speak a different protocol and are refused outright, "
            "because a wrong packet on HE firmware can reset the keyboard."
        )
        text.setWordWrap(True)
        text.setObjectName("Muted")
        sf.addWidget(text)
        root.addWidget(safe_card)

        # log
        log_card, lg = card("Activity")
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMinimumHeight(110)
        lg.addWidget(self.log)
        root.addWidget(log_card, 1)

        self.disconnect_btn.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.refresh_profiles()
        win.deviceChanged.connect(self.on_device)
        win.connectionChanged.connect(self.on_connection)
        win.batteryChanged.connect(self.on_battery)
        win.logLine.connect(self.append_log)

    # -- slots -------------------------------------------------------------
    def update_buttons(self) -> None:
        can_connect = (self.win.ident.can_write or self.dry_run.isChecked())
        self.connect_btn.setEnabled(can_connect and not self.win.connected)
        self.disconnect_btn.setEnabled(self.win.connected)
        self.refresh_btn.setEnabled(self.win.connected)

    def refresh_profiles(self) -> None:
        current = self.profile_combo.currentText()
        self.profile_combo.clear()
        self.profile_combo.addItems(self.win.store.names())
        if current:
            self.profile_combo.setCurrentText(current)

    def save_profile(self) -> None:
        name = self.profile_name.text().strip()
        if not name:
            self.append_log("type a profile name first")
            return
        self.win.save_profile(name)
        self.profile_name.clear()
        self.refresh_profiles()
        self.profile_combo.setCurrentText(name)

    def load_profile(self) -> None:
        name = self.profile_combo.currentText()
        if name:
            self.win.load_profile(name)

    def delete_profile(self) -> None:
        name = self.profile_combo.currentText()
        if name:
            self.win.delete_profile(name)
            self.refresh_profiles()

    def append_log(self, line: str) -> None:
        self.log.append(line)

    def on_device(self, ident) -> None:
        self.device_name.setText(ident.title)
        self.device_detail.setText(ident.detail)
        if ident.status == "supported":
            self.device_ids.setText("protocol: vendor HID, usage page 0xFF02 / usage 2")
        elif ident.status == "he":
            self.device_ids.setText("refused: HE protocol family")
        else:
            self.device_ids.setText("")
        self.update_buttons()

    def on_connection(self, connected: bool) -> None:
        self.update_buttons()
        if not connected:
            self.battery_value.setText("--")
            self.battery_state.setText("not connected")
            self.battery_bar.setValue(0)

    def on_battery(self, status) -> None:
        if status is None:
            self.battery_value.setText("--")
            self.battery_state.setText("no reply (dry run, or the keyboard is asleep)")
            self.battery_bar.setValue(0)
            return
        if status.battery is None:
            self.battery_value.setText("--")
        else:
            self.battery_value.setText(f"{status.battery}%")
            self.battery_bar.setValue(status.battery)
        self.battery_state.setText(status.power_state_name)

    def set_last(self, settings: P.LightSettings, custom_count: int) -> None:
        effect = P.EFFECTS_BY_MODE.get(settings.mode)
        name = effect.name if effect else f"mode {settings.mode}"
        if settings.mode == P.MODE_CUSTOM:
            self.last_mode.setText(f"Last applied: {name}, {custom_count} LEDs painted")
        else:
            self.last_mode.setText(f"Last applied: {name}")
        self.last_extra.setText(
            f"brightness {settings.brightness}/5 · speed {settings.speed}/5 · "
            f"{'left' if settings.direction else 'right'} · {P.COLORS[settings.color][0]}")


class LightingPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.settings = win.store.settings
        self.custom: dict[int, tuple[int, int, int]] = dict(win.store.custom)
        self._t = 0.0
        self._undo: list[dict[int, tuple[int, int, int]]] = []
        self._redo: list[dict[int, tuple[int, int, int]]] = []
        self._mirror_counter = 0

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)
        title = QLabel("Lighting")
        title.setObjectName("Hero")
        root.addWidget(title)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._effects_tab(), "Effects")
        self.tabs.addTab(self._per_key_tab(), "Per-key")
        root.addWidget(self.tabs, 1)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self._tick)
        self.timer.start(40)
        self._sync_controls()

    # -- effects tab -------------------------------------------------------
    def _effects_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(16)

        left = QVBoxLayout()
        left.setSpacing(10)
        grid = QGridLayout()
        grid.setSpacing(8)
        self.effect_group = QButtonGroup(self)
        self.effect_group.setExclusive(True)
        self._effect_buttons: dict[int, QPushButton] = {}
        for i, effect in enumerate(P.BUILTIN_EFFECTS):
            btn = QPushButton(effect.name)
            btn.setMinimumWidth(196)
            btn.setObjectName("Effect")
            btn.setCheckable(True)
            btn.clicked.connect(lambda _=False, m=effect.mode: self.select_effect(m))
            grid.addWidget(btn, i // 3, i % 3)
            self.effect_group.addButton(btn, effect.mode)
            self._effect_buttons[effect.mode] = btn
        for col in range(3):
            grid.setColumnStretch(col, 1)
        left.addLayout(grid)

        self.preview_view = KeyboardView()
        self.preview_view.setMinimumHeight(245)
        self.preview_view.setMaximumHeight(330)
        left.addWidget(self.preview_view, 0)
        note = QLabel("On-screen preview. It approximates the keyboard's own animation; "
                      "the board may move at a different speed.")
        note.setObjectName("Muted")
        note.setWordWrap(True)
        left.addWidget(note)
        left.addStretch(1)
        lay.addLayout(left, 3)

        right_card, right = card("Effect settings")
        right_card.setFixedWidth(300)

        self.brightness = self._slider_row(right, "Brightness", 1, 5)
        self.speed = self._slider_row(right, "Speed", 1, 5)

        right.addWidget(self._small("Direction"))
        dir_row = QHBoxLayout()
        self.dir_group = QButtonGroup(self)
        self.dir_buttons = []
        for value, label in ((P.DIRECTION_RIGHT, "Left to right"), (P.DIRECTION_LEFT, "Right to left")):
            b = QPushButton(label)
            b.setCheckable(True)
            b.clicked.connect(lambda _=False, v=value: self.set_direction(v))
            self.dir_group.addButton(b, value)
            self.dir_buttons.append(b)
            dir_row.addWidget(b)
        right.addLayout(dir_row)

        right.addWidget(self._small("Colour"))
        swatch_row = QHBoxLayout()
        swatch_row.setSpacing(6)
        self.colour_group = QButtonGroup(self)
        for idx, (name, rgb) in enumerate(P.COLORS):
            b = QPushButton()
            b.setObjectName("Swatch")
            b.setCheckable(True)
            b.setToolTip(name)
            if rgb:
                b.setStyleSheet(f"background: rgb({rgb[0]},{rgb[1]},{rgb[2]});")
            else:
                b.setStyleSheet("background: qlineargradient(x1:0,y1:0,x2:1,y2:1,"
                                "stop:0 #ff3b3b, stop:0.33 #ffd23b, stop:0.66 #3bff8a, stop:1 #3b8aff);")
            b.clicked.connect(lambda _=False, i=idx: self.set_colour(i))
            self.colour_group.addButton(b, idx)
            swatch_row.addWidget(b)
        right.addLayout(swatch_row)

        right.addSpacing(6)
        self.apply_btn = QPushButton("Apply to keyboard")
        self.apply_btn.setObjectName("Primary")
        self.apply_btn.clicked.connect(self.apply)
        right.addWidget(self.apply_btn)

        row = QHBoxLayout()
        self.off_btn = QPushButton("Lights off")
        self.off_btn.setObjectName("Danger")
        self.off_btn.clicked.connect(self.win.lights_off)
        self.on_btn = QPushButton("Lights on")
        self.on_btn.clicked.connect(self.win.lights_on)
        row.addWidget(self.off_btn)
        row.addWidget(self.on_btn)
        right.addLayout(row)

        self.mirror = QCheckBox("Mirror preview to keyboard")
        self.mirror.setToolTip("Sends live LED frames while the preview runs. The keyboard goes back "
                               "to its stored effect when you stop.")
        right.addWidget(self.mirror)
        right.addStretch(1)

        lay.addWidget(right_card, 0)
        return page

    # -- per-key tab -------------------------------------------------------
    def _per_key_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(16)

        left = QVBoxLayout()
        self.paint_view = KeyboardView(editable=True)
        self.paint_view.setMinimumHeight(300)
        self.paint_view.setMaximumHeight(340)
        self.paint_view.set_colours(self.custom)
        self.paint_view.painted.connect(self.paint_led)
        left.addWidget(self.paint_view, 0)
        hint = QLabel("Click or drag on the board to paint. The side/edge slots are the LEDs the vendor "
                      "layout does not map to a key; their physical positions are not documented.")
        hint.setObjectName("Muted")
        hint.setWordWrap(True)
        left.addWidget(hint)
        left.addStretch(1)
        lay.addLayout(left, 3)

        side, side_lay = card("Paint")
        side.setFixedWidth(300)

        side_lay.addWidget(self._small("Colour"))
        row = QHBoxLayout()
        self.paint_group = QButtonGroup(self)
        self._paint_swatches = []
        for rgb in ((255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0),
                    (255, 0, 255), (0, 255, 255), (255, 255, 255), (255, 128, 0)):
            b = QPushButton()
            b.setObjectName("Swatch")
            b.setCheckable(True)
            b.setStyleSheet(f"background: rgb({rgb[0]},{rgb[1]},{rgb[2]});")
            b.clicked.connect(lambda _=False, c=rgb: self.set_brush(c))
            self.paint_group.addButton(b)
            self._paint_swatches.append(b)
            row.addWidget(b)
        side_lay.addLayout(row)

        hex_row = QHBoxLayout()
        self.hex_edit = QLineEdit("#22d3ee")
        self.hex_edit.setMaxLength(7)
        self.hex_edit.returnPressed.connect(self.apply_hex)
        hex_apply = QPushButton("Use")
        hex_apply.clicked.connect(self.apply_hex)
        hex_row.addWidget(self.hex_edit)
        hex_row.addWidget(hex_apply)
        side_lay.addLayout(hex_row)

        side_lay.addWidget(self._small("Presets"))
        preset_row = QHBoxLayout()
        self.presets = QComboBox()
        self.presets.addItems(["Rainbow", "Vertical gradient", "WASD + arrows", "Mono cyan"])
        add_preset = QPushButton("Apply")
        add_preset.clicked.connect(self.apply_preset)
        preset_row.addWidget(self.presets)
        preset_row.addWidget(add_preset)
        side_lay.addLayout(preset_row)

        side_lay.addSpacing(4)
        undo_row = QHBoxLayout()
        self.undo_btn = QPushButton("Undo")
        self.undo_btn.clicked.connect(self.undo)
        self.redo_btn = QPushButton("Redo")
        self.redo_btn.clicked.connect(self.redo)
        self.erase_btn = QPushButton("Erase all")
        self.erase_btn.setObjectName("Danger")
        self.erase_btn.clicked.connect(self.erase_all)
        undo_row.addWidget(self.undo_btn)
        undo_row.addWidget(self.redo_btn)
        undo_row.addWidget(self.erase_btn)
        side_lay.addLayout(undo_row)

        self.send_btn = QPushButton("Send to keyboard")
        self.send_btn.setObjectName("Primary")
        self.send_btn.clicked.connect(self.send_custom)
        side_lay.addWidget(self.send_btn)
        self.painted_count = QLabel("0 keys painted")
        self.painted_count.setObjectName("Muted")
        side_lay.addWidget(self.painted_count)
        side_lay.addStretch(1)

        lay.addWidget(side, 0)
        self._brush: tuple[int, int, int] = (34, 211, 238)
        self._paint_swatches[0].setChecked(True)
        return page

    # -- helpers -----------------------------------------------------------
    def _small(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setObjectName("CardTitle")
        return label

    def _slider_row(self, parent_layout, label: str, lo: int, hi: int) -> QSlider:
        row = QHBoxLayout()
        name = QLabel(label)
        name.setObjectName("CardTitle")
        value = QLabel(str(hi))
        value.setObjectName("Muted")
        slider = QSlider(Qt.Horizontal)
        slider.setRange(lo, hi)
        slider.setValue(hi)
        slider.valueChanged.connect(lambda v, l=value: l.setText(str(v)))
        row.addWidget(name)
        row.addStretch(1)
        row.addWidget(value)
        parent_layout.addLayout(row)
        parent_layout.addWidget(slider)
        return slider

    # -- state -------------------------------------------------------------
    def _sync_controls(self) -> None:
        s = self.settings
        btn = self._effect_buttons.get(s.mode)
        if btn:
            btn.setChecked(True)
        self.brightness.setValue(s.brightness)
        self.speed.setValue(s.speed)
        for b in self.dir_buttons:
            b.setChecked(self.dir_group.id(b) == s.direction)
        for b in self.colour_group.buttons():
            b.setChecked(self.colour_group.id(b) == s.color)
        self._update_counts()

    def refresh_from_store(self) -> None:
        self.settings = self.win.store.settings
        self.custom = dict(self.win.store.custom)
        self._sync_controls()
        self._update_counts()

    def _update_counts(self) -> None:
        lit = sum(1 for rgb in self.custom.values() if max(rgb) > 8)
        self.painted_count.setText(f"{lit} LEDs painted")
        self.paint_view.set_colours(self.custom)
        self.undo_btn.setEnabled(bool(self._undo))
        self.redo_btn.setEnabled(bool(self._redo))

    def _push_undo(self) -> None:
        self._undo.append(dict(self.custom))
        self._undo = self._undo[-40:]
        self._redo.clear()

    def select_effect(self, mode: int) -> None:
        self.settings.mode = mode
        btn = self._effect_buttons.get(mode)
        if btn is not None:
            btn.setChecked(True)
        if mode == P.MODE_CUSTOM:
            self.tabs.setCurrentIndex(1)

    def set_direction(self, value: int) -> None:
        self.settings.direction = value

    def set_colour(self, index: int) -> None:
        self.settings.color = index

    def set_brush(self, rgb: tuple[int, int, int]) -> None:
        self._brush = rgb
        self.hex_edit.setText("#%02x%02x%02x" % rgb)

    def apply_hex(self) -> None:
        try:
            self._brush = P.parse_hex_color(self.hex_edit.text())
        except ValueError:
            self.hex_edit.setText("#%02x%02x%02x" % self._brush)

    def paint_led(self, led: int) -> None:
        self._push_undo()
        self.custom[led] = self._brush
        self._update_counts()

    def undo(self) -> None:
        if self._undo:
            self._redo.append(dict(self.custom))
            self.custom = self._undo.pop()
            self._update_counts()

    def redo(self) -> None:
        if self._redo:
            self._undo.append(dict(self.custom))
            self.custom = self._redo.pop()
            self._update_counts()

    def erase_all(self) -> None:
        self._push_undo()
        self.custom = {}
        self._update_counts()

    def apply_preset(self) -> None:
        name = self.presets.currentText()
        self._push_undo()
        self.custom = build_preset(name)
        self._update_counts()

    # -- actions -----------------------------------------------------------
    def apply(self) -> None:
        self.settings.brightness = self.brightness.value()
        self.settings.speed = self.speed.value()
        self.win.apply_settings(self.settings)

    def send_custom(self) -> None:
        self.settings.mode = P.MODE_CUSTOM
        self.win.apply_custom(self.custom)

    # -- preview -----------------------------------------------------------
    def _tick(self) -> None:
        self._t += 0.04
        effect = P.EFFECTS_BY_MODE.get(self.settings.mode)
        key = effect.key if effect else "static"
        if self.tabs.currentIndex() == 0:
            frame = preview.frame(key, self.settings, self._t, self.custom)
            self.preview_view.set_colours(frame)
            if self.mirror.isChecked() and self.win.connected:
                self._mirror_counter += 1
                if self._mirror_counter % 2 == 0:      # ~12 fps, gentle on the board
                    self.win.send_live_frame(frame)


def build_preset(name: str) -> dict[int, tuple[int, int, int]]:
    out: dict[int, tuple[int, int, int]] = {}
    x0, y0, x1, y1 = layout.content_bounds()
    wasd = {0x14, 0x1A, 0x16, 0x07, 0x52, 0x50, 0x51, 0x4F}
    for key in layout.KEYS:
        x = (key.rect[0] - x0) / (x1 - x0)
        y = (key.rect[1] - y0) / (y1 - y0)
        if name == "Rainbow":
            import colorsys
            r, g, b = colorsys.hsv_to_rgb(x, 1.0, 1.0)
            out[key.led] = (int(r * 255), int(g * 255), int(b * 255))
        elif name == "Vertical gradient":
            out[key.led] = (int(34 + 200 * y), int(211 * (1 - y)), 238)
        elif name == "WASD + arrows":
            if key.code in wasd:
                out[key.led] = (255, 40, 60)
        elif name == "Mono cyan":
            out[key.led] = (34, 211, 238)
    return out


class AboutPage(QWidget):
    def __init__(self, win):
        super().__init__()
        self.win = win
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(14)
        title = QLabel("About")
        title.setObjectName("Hero")
        root.addWidget(title)

        card1, body = card("AK820 Studio")
        text = QLabel(
            f"Version {VERSION}. A lighting and per-key colour app for the AJAZZ AK820 Max "
            "(tri-mode RGB family), in the same shell as Kumara RGB Studio.\n\n"
            "It talks to the keyboard directly over USB HID: no vendor driver, no admin rights, "
            "no background service. Everything it sends was confirmed on real hardware by the "
            "projects credited below."
        )
        text.setWordWrap(True)
        body.addWidget(text)
        root.addWidget(card1)

        card2, limits = card("Limits you should know")
        lim = QLabel(
            "· The keyboard cannot report its lighting back, so this app remembers what it sent "
            "in a local profile file. If you change lighting with Fn shortcuts, the app will not know.\n"
            "· Bluetooth exposes no settings; use the cable or the 2.4 GHz dongle.\n"
            "· This board is not VIA/QMK compatible, and the app does not touch firmware.\n"
            "· Close the official AJAZZ driver while this app is running: one program at a time "
            "should talk to the keyboard.\n"
            "· The on-screen preview is an approximation drawn by the app."
        )
        lim.setWordWrap(True)
        limits.addWidget(lim)
        root.addWidget(card2)

        card3, credits = card("Protocol credits")
        cred = QLabel(
            "Protocol reverse engineering: openajazz (shrey715, MIT) and ajazzctl "
            "(prasoondev/ajazz-linux, MIT). Key-to-LED map: ajazzctl (MIT). "
            "Both projects verified the lighting, per-key and battery packets on an AK820 Max Plus.\n\n"
            "AJAZZ and AK820 are trademarks of their owner. This app is unofficial."
        )
        cred.setWordWrap(True)
        cred.setObjectName("Muted")
        credits.addWidget(cred)
        root.addWidget(card3)
        root.addStretch(1)
