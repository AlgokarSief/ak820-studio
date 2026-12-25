"""Application shell: sidebar, pages, and the controller that talks to the board."""
from __future__ import annotations

import datetime

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QApplication, QFrame, QHBoxLayout, QLabel, QMainWindow, QPushButton,
    QStackedWidget, QVBoxLayout, QWidget,
)

from .. import devices, protocol as P
from ..keyboard import Keyboard
from ..profiles import Store
from ..transport import HID_AVAILABLE, HID_IMPORT_ERROR, TransportError, probe
from . import theme
from .pages import AboutPage, DashboardPage, LightingPage, VERSION

NAV = (
    ("Dashboard", theme.CYAN),
    ("Lighting", theme.PURPLE),
    ("About", theme.ORANGE),
)


class MainWindow(QMainWindow):
    deviceChanged = Signal(object)
    connectionChanged = Signal(bool)
    batteryChanged = Signal(object)
    logLine = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowTitle("AK820 Studio")
        self.resize(1180, 780)
        self.setMinimumSize(980, 680)

        self.store = Store()
        self.ident = devices.identify(None, None)
        self.kb: Keyboard | None = None
        self.dry_run = False
        self._live_started = False

        central = QWidget()
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        self.setCentralWidget(central)
        layout.addWidget(self._sidebar())

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(22, 20, 22, 20)
        self.stack = QStackedWidget()
        body_layout.addWidget(self.stack)
        layout.addWidget(body, 1)

        self.dashboard = DashboardPage(self)
        self.lighting = LightingPage(self)
        self.about = AboutPage(self)
        for page in (self.dashboard, self.lighting, self.about):
            self.stack.addWidget(page)

        self.battery_timer = QTimer(self)
        self.battery_timer.setInterval(5000)
        self.battery_timer.timeout.connect(self.refresh_battery)

        self._set_page(0)
        if HID_AVAILABLE:
            self._log("hidapi loaded")
        else:
            self._log(f"hidapi unavailable: {HID_IMPORT_ERROR}")
        self.scan()

    # -- chrome ------------------------------------------------------------
    def _sidebar(self) -> QWidget:
        side = QFrame()
        side.setObjectName("Sidebar")
        side.setFixedWidth(216)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(16, 20, 16, 16)
        lay.setSpacing(6)

        brand = QLabel("AK820 Studio")
        brand.setObjectName("Brand")
        sub = QLabel("AJAZZ AK820 Max")
        sub.setObjectName("BrandSub")
        lay.addWidget(brand)
        lay.addWidget(sub)
        lay.addSpacing(18)

        self.nav_buttons: list[QPushButton] = []
        for i, (name, colour) in enumerate(NAV):
            btn = QPushButton(name)
            btn.setObjectName("Nav")
            btn.setCheckable(True)
            btn.setStyleSheet(
                f"QPushButton#Nav {{ border-left: 3px solid transparent; }}"
                f"QPushButton#Nav:checked {{ border-left: 3px solid {colour}; }}"
            )
            btn.clicked.connect(lambda _=False, idx=i: self._set_page(idx))
            lay.addWidget(btn)
            self.nav_buttons.append(btn)

        lay.addStretch(1)
        self.side_status = QLabel("not connected")
        self.side_status.setObjectName("Muted")
        self.side_status.setWordWrap(True)
        lay.addWidget(self.side_status)
        version = QLabel(f"v{VERSION}")
        version.setObjectName("Muted")
        lay.addWidget(version)
        return side

    def _set_page(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        for i, btn in enumerate(self.nav_buttons):
            btn.setChecked(i == index)

    def _log(self, line: str) -> None:
        stamp = datetime.datetime.now().strftime("%H:%M:%S")
        self.logLine.emit(f"[{stamp}] {line}")

    # -- device ------------------------------------------------------------
    def scan(self) -> None:
        try:
            ident, info, found = probe()
        except TransportError as exc:
            self._log(f"device scan failed: {exc}")
            return
        self.ident = ident
        self.deviceChanged.emit(ident)
        if info is not None:
            self._log(f"found {info.label} · usage page "
                      f"{info.usage_page if info.usage_page is None else hex(info.usage_page)}"
                      f"{'' if not info.is_config_interface else ' (config interface)'}")
        else:
            self._log("no AJAZZ keyboard found on USB")
        if ident.status == "he":
            self._log("HE board detected: refusing to write anything to it")
        elif ident.status == "unknown":
            self._log("unrecognised device: nothing will be written to it")

    def connect(self) -> None:
        if self.kb is not None:
            return
        try:
            kb, ident = Keyboard.open(dry_run=self.dry_run, log=self._log)
        except TransportError as exc:
            self._log(f"connect failed: {exc}")
            return
        self.kb = kb
        self.ident = ident
        self.deviceChanged.emit(ident)
        self.connectionChanged.emit(True)
        mode = "dry run - packets printed, nothing sent" if self.dry_run else "connected"
        self.side_status.setText(f"{mode}\n{ident.title}")
        self._log(mode)
        self.battery_timer.start()
        self.refresh_battery()

    def disconnect(self) -> None:
        self.battery_timer.stop()
        if self.kb is not None:
            self.kb.close()
            self.kb = None
        self._live_started = False
        self.connectionChanged.emit(False)
        self.side_status.setText("not connected")
        self._log("disconnected")

    @property
    def connected(self) -> bool:
        return self.kb is not None and self.kb.connected

    def set_dry_run(self, enabled: bool) -> None:
        self.dry_run = bool(enabled)
        if self.connected:
            self.disconnect()
            self.connect()
        else:
            self._log("dry run " + ("on" if enabled else "off"))

    def refresh_battery(self) -> None:
        if not self.connected:
            return
        assert self.kb is not None
        try:
            status = self.kb.status()
        except TransportError as exc:
            self._log(f"status query failed: {exc}")
            self.batteryChanged.emit(None)
            return
        self.batteryChanged.emit(status)
        if status is not None and status.battery is not None:
            self._log(f"battery {status.battery}% · {status.power_state_name}")

    # -- lighting ----------------------------------------------------------
    def _require(self) -> bool:
        if not self.connected:
            self._log("not connected: press Connect first (dry run works without the board)")
            return False
        return True

    def apply_settings(self, settings: P.LightSettings) -> None:
        if not self._require():
            return
        assert self.kb is not None
        try:
            self.kb.apply_effect(settings)
        except (TransportError, P.ProtocolError) as exc:
            self._log(f"could not apply effect: {exc}")
            return
        self.store.lights_off = False
        self.store.remember(settings=settings)
        self.dashboard.set_last(settings, len(self.store.custom))
        effect = P.EFFECTS_BY_MODE.get(settings.mode)
        self._log(f"applied {effect.name if effect else settings.mode} · brightness "
                  f"{settings.brightness} · speed {settings.speed}")

    def apply_custom(self, leds: dict[int, tuple[int, int, int]]) -> None:
        if not self._require():
            return
        assert self.kb is not None
        settings = self.lighting.settings
        try:
            self.kb.apply_custom(leds, brightness=settings.brightness)
        except (TransportError, P.ProtocolError) as exc:
            self._log(f"could not send per-key colours: {exc}")
            return
        settings.mode = P.MODE_CUSTOM
        self.store.lights_off = False
        self.store.remember(settings=settings, custom=leds)
        self.dashboard.set_last(settings, len(leds))
        self._log(f"stored per-key colours for {len(leds)} LEDs")

    def lights_off(self) -> None:
        if not self._require():
            return
        assert self.kb is not None
        try:
            self.kb.lights_off()
        except (TransportError, P.ProtocolError) as exc:
            self._log(f"could not turn the lights off: {exc}")
            return
        self.store.lights_off = True
        self.store.save()
        self._log("lights off (all LEDs black, previous settings kept locally)")

    def lights_on(self) -> None:
        if not self._require():
            return
        assert self.kb is not None
        settings = self.store.settings
        try:
            if settings.mode == P.MODE_CUSTOM:
                self.kb.apply_custom(self.store.custom, brightness=settings.brightness)
            else:
                self.kb.apply_effect(settings)
        except (TransportError, P.ProtocolError) as exc:
            self._log(f"could not restore lighting: {exc}")
            return
        self.store.lights_off = False
        self.store.save()
        self._log("lights restored to the last setting")

    # -- profiles ----------------------------------------------------------
    def save_profile(self, name: str) -> None:
        try:
            self.store.save_profile(name)
        except ValueError as exc:
            self._log(f"could not save profile: {exc}")
            return
        self._log(f'profile "{name}" saved')

    def load_profile(self, name: str) -> None:
        try:
            settings, custom = self.store.load_profile(name)
        except KeyError:
            self._log(f'profile "{name}" not found')
            return
        self.store.remember(settings=settings, custom=custom)
        self.lighting.refresh_from_store()
        self.dashboard.set_last(settings, len(custom))
        self._log(f'profile "{name}" loaded')
        if self.connected:
            if settings.mode == P.MODE_CUSTOM:
                self.apply_custom(custom)
            else:
                self.apply_settings(settings)

    def delete_profile(self, name: str) -> None:
        self.store.delete_profile(name)
        self._log(f'profile "{name}" deleted')

    def send_live_frame(self, frame: dict[int, tuple[int, int, int]]) -> None:
        if not self.connected or self.kb is None:
            return
        try:
            if not self._live_started:
                self.kb.begin_live()
                self._live_started = True
            self.kb.send_live_frame(frame)
        except (TransportError, P.ProtocolError) as exc:
            self._log(f"live frame failed: {exc}")
            self._live_started = False


def main() -> int:
    app = QApplication.instance() or QApplication([])
    app.setApplicationName("AK820 Studio")
    app.setStyleSheet(theme.stylesheet())
    window = MainWindow()
    window.show()
    return app.exec()
