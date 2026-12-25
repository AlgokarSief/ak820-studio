"""Which keyboard is plugged in, and what may we do with it.

The AK820 Max name covers several boards with different protocols. Only the
tri-mode RGB family (AK820 Max / Max Plus, 1a2c:a036 wired and 1a2c:8fff
dongle) speaks the protocol this app implements. The magnetic-switch (HE)
boards are a different protocol family and are refused, because sending the
wrong packet to HE firmware can factory-reset the keyboard.
"""
from __future__ import annotations

from dataclasses import dataclass

# --- the family this app drives ----------------------------------------------
SUPPORTED_IDS: dict[tuple[int, int], str] = {
    (0x1A2C, 0xA036): "USB cable",
    (0x1A2C, 0x8FFF): "2.4 GHz dongle",
}
VENDOR_AJAZZ = 0x1A2C
CONFIG_USAGE_PAGE = 0xFF02
CONFIG_USAGE = 0x02

# --- recognised but not supported -------------------------------------------
HE_IDS: dict[tuple[int, int], str] = {
    (0x0C45, 0x8033): "AK820 Max HE (Sonix controller)",
    (0x0C45, 0xFEFC): "AK820 Max Ultra HE (Sonix controller)",
    (0x0416, 0x7372): "AK820 Max Magnetic (Nuvoton M484)",
}

OTHER_VENDORS = {0x0C45: "Sonix", 0x0416: "Nuvoton"}

HE_MESSAGE = (
    "This is an HE (magnetic switch) board. It speaks a different protocol "
    "family from the one this app implements, and a wrong packet on HE "
    "firmware can factory-reset the keyboard, so nothing will be written to it."
)
UNKNOWN_MESSAGE = (
    "This device is not a board this app knows how to drive. Nothing will be "
    "written to it."
)


@dataclass(frozen=True)
class Identification:
    status: str          # "supported" | "he" | "unknown" | "none"
    title: str
    detail: str
    connection: str = ""

    @property
    def can_write(self) -> bool:
        return self.status == "supported"


def identify(vid: int | None, pid: int | None) -> Identification:
    if vid is None or pid is None:
        return Identification("none", "No keyboard found",
                              "Plug the AK820 Max in with the cable, or use its 2.4 GHz dongle.")
    if (vid, pid) in SUPPORTED_IDS:
        connection = SUPPORTED_IDS[(vid, pid)]
        return Identification(
            "supported", "AJAZZ AK820 Max / Max Plus",
            f"Tri-mode RGB board over {connection.lower()} "
            f"({vid:04X}:{pid:04X}). Lighting, per-key RGB and battery are supported.",
            connection)
    if (vid, pid) in HE_IDS:
        return Identification("he", HE_IDS[(vid, pid)],
                              f"{HE_MESSAGE} ({vid:04X}:{pid:04X})")
    vendor = OTHER_VENDORS.get(vid)
    if vendor or vid == VENDOR_AJAZZ:
        name = f"{vendor} device" if vendor else "AJAZZ device"
        return Identification("unknown", f"{name} {vid:04X}:{pid:04X}", UNKNOWN_MESSAGE)
    return Identification("unknown", f"Unrecognised device {vid:04X}:{pid:04X}", UNKNOWN_MESSAGE)


def is_supported(vid: int, pid: int) -> bool:
    return (vid, pid) in SUPPORTED_IDS
