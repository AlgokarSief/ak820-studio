"""Talking to the keyboard: hidapi transport, dry-run transport, discovery.

On Windows this needs no driver and no admin rights: the keyboard's vendor
interface is an ordinary HID collection, so hidapi reaches it through the HID
class driver. Only the vendor collection is opened (usage page 0xFF02), never
the typing interfaces.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field

from . import devices, protocol as P

try:  # hidapi is the only third-party runtime dependency
    import hid  # type: ignore
    HID_AVAILABLE = True
    HID_IMPORT_ERROR = ""
except Exception as exc:  # pragma: no cover - depends on the machine
    hid = None  # type: ignore
    HID_AVAILABLE = False
    HID_IMPORT_ERROR = str(exc)

READ_TIMEOUT_MS = 500


@dataclass
class DeviceInfo:
    vid: int
    pid: int
    product: str = ""
    manufacturer: str = ""
    serial: str = ""
    path: bytes | str = b""
    usage_page: int | None = None
    usage: int | None = None
    interface: int | None = None

    @property
    def is_config_interface(self) -> bool:
        return self.usage_page == devices.CONFIG_USAGE_PAGE and self.usage == devices.CONFIG_USAGE

    @property
    def label(self) -> str:
        name = self.product or self.manufacturer or "unknown device"
        return f"{name} ({self.vid:04X}:{self.pid:04X})"


class TransportError(Exception):
    pass


class Transport:
    """Send/receive 64-byte packets."""

    name = "transport"
    connected = False

    def write(self, packet: bytes) -> None:
        raise NotImplementedError

    def read(self, timeout_ms: int = READ_TIMEOUT_MS) -> bytes | None:
        raise NotImplementedError

    def close(self) -> None:
        pass


class DryRunTransport(Transport):
    """Prints every packet instead of sending it. Nothing touches the keyboard."""

    name = "dry run"

    def __init__(self, log=None):
        self.connected = True
        self.packets: list[bytes] = []
        self.log = log or (lambda line: None)

    def write(self, packet: bytes) -> None:
        P.assert_allowed(packet)
        self.packets.append(packet)
        self.log(f"[dry run] {P.describe(packet)}")

    def read(self, timeout_ms: int = READ_TIMEOUT_MS) -> bytes | None:
        return None

    def clear(self) -> None:
        self.packets.clear()


class HidTransport(Transport):
    name = "usb hid"

    def __init__(self, info: DeviceInfo):
        if not HID_AVAILABLE:
            raise TransportError(f"hidapi is not available: {HID_IMPORT_ERROR}")
        self.info = info
        self._dev = hid.device()
        self._dev.open_path(info.path)
        try:
            self._dev.set_nonblocking(1)
        except Exception:
            pass
        self.connected = True

    def write(self, packet: bytes) -> None:
        P.assert_allowed(packet)
        # hidapi wants the report ID as the first byte; this board uses ID 0.
        self._dev.write(b"\x00" + bytes(packet))

    def read(self, timeout_ms: int = READ_TIMEOUT_MS) -> bytes | None:
        deadline = time.monotonic() + timeout_ms / 1000.0
        while time.monotonic() < deadline:
            data = self._dev.read(P.PACKET_LEN + 1, 20)
            if data:
                raw = bytes(data)
                if len(raw) == P.PACKET_LEN + 1:   # strip the report ID
                    raw = raw[1:]
                return raw
            time.sleep(0.01)
        return None

    def close(self) -> None:
        try:
            self._dev.close()
        finally:
            self.connected = False


def enumerate_devices(include_all: bool = False) -> list[DeviceInfo]:
    """List candidate HID collections (config interface first)."""
    if not HID_AVAILABLE:
        return []
    out: list[DeviceInfo] = []
    try:
        entries = hid.enumerate()
    except Exception as exc:  # pragma: no cover - platform dependent
        raise TransportError(f"could not enumerate HID devices: {exc}") from exc
    for e in entries:
        vid = int(e.get("vendor_id") or 0)
        pid = int(e.get("product_id") or 0)
        if not include_all and vid not in (devices.VENDOR_AJAZZ, *devices.OTHER_VENDORS):
            continue
        out.append(DeviceInfo(
            vid=vid, pid=pid,
            product=e.get("product_string") or "",
            manufacturer=e.get("manufacturer_string") or "",
            serial=e.get("serial_number") or "",
            path=e.get("path") or b"",
            usage_page=e.get("usage_page"),
            usage=e.get("usage"),
            interface=e.get("interface_number"),
        ))
    out.sort(key=lambda d: (not devices.is_supported(d.vid, d.pid), not d.is_config_interface))
    return out


def probe() -> tuple[devices.Identification, DeviceInfo | None, list[DeviceInfo]]:
    """Find the best candidate and identify it. Never writes anything."""
    found = enumerate_devices()
    if not found:
        return devices.identify(None, None), None, []

    supported = [d for d in found if devices.is_supported(d.vid, d.pid)]
    if supported:
        # Prefer the vendor configuration collection, then the cable over the dongle.
        supported.sort(key=lambda d: (not d.is_config_interface,
                                      d.pid != 0xA036,
                                      d.interface not in (0, None)))
        chosen = supported[0]
        return devices.identify(chosen.vid, chosen.pid), chosen, found

    he = [d for d in found if (d.vid, d.pid) in devices.HE_IDS]
    if he:
        ident = devices.identify(he[0].vid, he[0].pid)
        return ident, he[0], found

    other = found[0]
    return devices.identify(other.vid, other.pid), other, found


def open_keyboard(dry_run: bool = False, log=None) -> tuple[Transport, devices.Identification]:
    """Open the vendor interface of a supported board, or refuse with a reason."""
    ident, info, _ = probe()
    if dry_run:
        return DryRunTransport(log=log), ident
    if not ident.can_write:
        raise TransportError(ident.detail)
    if info is None:
        raise TransportError("no keyboard found")
    return HidTransport(info), ident
