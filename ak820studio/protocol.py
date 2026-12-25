"""AJAZZ AK820 Max / Max Plus vendor protocol: packet building and parsing.

Everything here is pure (no I/O) so it can be unit tested without a keyboard.

Wire format (vendor interface, HID usage page 0xFF02 / usage 0x02):
  * host -> device: 64-byte HID output report, report ID 0
  * device -> host: 64-byte HID input report
  * every packet starts with the magic AA 55 CC 33 followed by a command byte

Provenance: the packet layout, command bytes, effect table and colour palette
come from the reverse engineering of the vendor's DeviceDriver.exe published in
shrey715/openajazz (PROTOCOL.md, MIT) and prasoondev/ajazz-linux
(ajazzctl/protocol.py, MIT). Lighting, colours, per-key RGB, live frames and
the status reply were confirmed on real AK820 Max Plus hardware; see
THIRD_PARTY.md.
"""
from __future__ import annotations

from dataclasses import dataclass, field

PACKET_LEN = 64
MAGIC = bytes((0xAA, 0x55, 0xCC, 0x33))

# --- command bytes (offset 4) -------------------------------------------------
CMD_KEY_ASSIGN = 0x04        # [5]=layer+1 [6]=key HID code [7]=target (0=default)
CMD_SET_LIGHT = 0x07         # [5]=mode-1 [6]=bright-1 [7]=speed-1 [8]=dir [9]=color
CMD_RESET = 0x08             # restore keyboard defaults (DESTRUCTIVE - never sent by this app)
CMD_STREAM_BEGIN = 0x09      # sent before live frames
CMD_CUSTOM_PREPARE = 0x0B    # sent after selecting custom mode
CMD_SLEEP_TIME = 0x0C        # [5]=index into SLEEP_TIMES
CMD_RESPONSE_TIME = 0x0D     # [5]=index into RESPONSE_TIMES
CMD_STATUS = 0x0E            # reply [5]=battery % [6]=power state
CMD_FN_SWITCH = 0x10         # [5]=0 normal / 1 Fn-switched

# per-key RGB travels as 6 chunks of 54 bytes (18 LEDs x RGB) = 108 LEDs
CHUNK_DATA_LEN = 54
CHUNK_COUNT = 6
LED_COUNT = CHUNK_DATA_LEN * CHUNK_COUNT // 3          # 108
CUSTOM_CHUNK_BASE = 0xF6     # stored colours for custom mode (0xF6..0xFB)
LIVE_CHUNK_BASE = 0xF0       # real-time frame, not stored (0xF0..0xF5)

MODE_CUSTOM = 24
MODE_MUSIC = 22
MODE_SCREEN = 23

# attribute bits from the vendor layout file (kb-k600t.xml <light><info attribute=>)
ATTR_BRIGHTNESS = 0x01
ATTR_SPEED = 0x02
ATTR_DIRECTION = 0x04
ATTR_COLOR = 0x40
ATTR_CUSTOM = 0x100

# Commands this app is allowed to put on the wire. Firmware update, factory
# reset (0x08), macro upload (0x00-0x02) and the unknown 0x0A are excluded on
# purpose: nothing unverified ever reaches the keyboard.
ALLOWED_COMMANDS: frozenset[int] = frozenset(
    {CMD_SET_LIGHT, CMD_STREAM_BEGIN, CMD_CUSTOM_PREPARE, CMD_SLEEP_TIME,
     CMD_RESPONSE_TIME, CMD_STATUS, CMD_FN_SWITCH}
    | set(range(LIVE_CHUNK_BASE, LIVE_CHUNK_BASE + CHUNK_COUNT))
    | set(range(CUSTOM_CHUNK_BASE, CUSTOM_CHUNK_BASE + CHUNK_COUNT))
)

COMMAND_NAMES = {
    CMD_SET_LIGHT: "set lighting effect",
    CMD_STREAM_BEGIN: "begin live LED stream",
    CMD_CUSTOM_PREPARE: "prepare custom mode",
    CMD_SLEEP_TIME: "sleep timer",
    CMD_RESPONSE_TIME: "key response gear",
    CMD_STATUS: "status query",
    CMD_FN_SWITCH: "Fn switch",
    CMD_RESET: "factory reset",
}


class ProtocolError(Exception):
    pass


class UnsafePacket(ProtocolError):
    """Raised instead of sending a command this app does not trust."""


@dataclass(frozen=True)
class Effect:
    mode: int
    key: str
    name: str
    attributes: int

    @property
    def has_brightness(self) -> bool:
        return bool(self.attributes & ATTR_BRIGHTNESS)

    @property
    def has_speed(self) -> bool:
        return bool(self.attributes & ATTR_SPEED)

    @property
    def has_direction(self) -> bool:
        return bool(self.attributes & ATTR_DIRECTION)

    @property
    def has_color(self) -> bool:
        return bool(self.attributes & ATTR_COLOR)

    @property
    def is_custom(self) -> bool:
        return self.mode == MODE_CUSTOM


# Modes enabled for this keyboard in the vendor layout file; names translated
# from the vendor language file. The 16 built-in effects plus custom per-key.
EFFECTS: tuple[Effect, ...] = (
    Effect(1, "ripple-lr", "Left and right ripples", 71),
    Effect(2, "starry", "Starry dots", 3),
    Effect(3, "ripple-ud", "Up and down ripples", 71),
    Effect(4, "ejection", "Bidirectional ejection", 67),
    Effect(5, "spectrum", "Spectral cycle", 3),
    Effect(6, "kaleidoscope", "Kaleidoscope", 71),
    Effect(7, "static", "Static constant light", 65),
    Effect(8, "breathing", "Overall breathing", 67),
    Effect(9, "cross", "Cross operation", 71),
    Effect(11, "key-breathing", "Single key breathing", 67),
    Effect(12, "scroll", "Picture scroll", 67),
    Effect(15, "top-bottom", "Top three, bottom three", 67),
    Effect(16, "rain", "Falling rain", 67),
    Effect(17, "windmill", "Windmill", 67),
    Effect(18, "sine", "Sine wave", 67),
    Effect(19, "galloping", "Galloping horse", 71),
    Effect(MODE_CUSTOM, "custom", "Custom (per-key colours)", ATTR_CUSTOM),
)
EFFECTS_BY_KEY = {e.key: e for e in EFFECTS}
EFFECTS_BY_MODE = {e.mode: e for e in EFFECTS}
BUILTIN_EFFECTS = tuple(e for e in EFFECTS if not e.is_custom)

# Fixed palette (vendor UI buttons 0x58..0x5F; colorindex = button id - 0x58)
COLORS: tuple[tuple[str, tuple[int, int, int] | None], ...] = (
    ("red", (255, 0, 0)),
    ("green", (0, 255, 0)),
    ("blue", (0, 0, 255)),
    ("yellow", (255, 255, 0)),
    ("magenta", (255, 0, 255)),
    ("cyan", (0, 255, 255)),
    ("white", (255, 255, 255)),
    ("rainbow", None),
)
COLOR_INDEX = {name: i for i, (name, _) in enumerate(COLORS)}

BRIGHTNESS_RANGE = range(1, 6)   # vendor "brightness_max=5"
SPEED_RANGE = range(1, 6)        # vendor "speed_max=5"
DIRECTION_RIGHT = 0
DIRECTION_LEFT = 1

SLEEP_TIMES = ("5min", "15min", "30min", "never")
RESPONSE_TIMES = ("1", "2", "3")
POWER_STATES = {0: "no device", 1: "charging", 2: "on battery", 3: "fully charged"}


def build(cmd: int, payload: bytes | list[int] = b"") -> bytes:
    """Return a 64-byte packet: MAGIC, cmd, payload, zero padding."""
    if not 0 <= cmd <= 0xFF:
        raise ValueError(f"command byte out of range: {cmd}")
    payload = bytes(payload)
    if len(payload) > PACKET_LEN - 5:
        raise ValueError(f"payload too long: {len(payload)} > {PACKET_LEN - 5}")
    pkt = MAGIC + bytes((cmd,)) + payload
    return pkt + bytes(PACKET_LEN - len(pkt))


def assert_allowed(packet: bytes) -> None:
    """Refuse any packet whose command byte is not on the verified list."""
    if len(packet) != PACKET_LEN or packet[:4] != MAGIC:
        raise UnsafePacket("malformed packet")
    cmd = packet[4]
    if cmd not in ALLOWED_COMMANDS:
        raise UnsafePacket(f"command 0x{cmd:02X} is not in the verified set")


def describe(packet: bytes) -> str:
    """One human line for the dry-run log."""
    cmd = packet[4] if len(packet) > 4 else -1
    name = COMMAND_NAMES.get(cmd, f"chunk 0x{cmd:02X}")
    if CUSTOM_CHUNK_BASE <= cmd < CUSTOM_CHUNK_BASE + CHUNK_COUNT:
        name = f"custom colours chunk {cmd - CUSTOM_CHUNK_BASE + 1}/6"
    elif LIVE_CHUNK_BASE <= cmd < LIVE_CHUNK_BASE + CHUNK_COUNT:
        name = f"live frame chunk {cmd - LIVE_CHUNK_BASE + 1}/6"
    return f"{packet[:12].hex(' ')}  ({name})"


@dataclass
class LightSettings:
    mode: int = 7
    brightness: int = 5
    speed: int = 4
    direction: int = DIRECTION_RIGHT
    color: int = COLOR_INDEX["rainbow"]

    def validate(self) -> None:
        if self.mode not in EFFECTS_BY_MODE:
            raise ValueError(f"unsupported mode {self.mode}")
        if self.brightness not in BRIGHTNESS_RANGE:
            raise ValueError(f"brightness must be 1..5, got {self.brightness}")
        if self.speed not in SPEED_RANGE:
            raise ValueError(f"speed must be 1..5, got {self.speed}")
        if self.direction not in (DIRECTION_LEFT, DIRECTION_RIGHT):
            raise ValueError(f"direction must be 0 or 1, got {self.direction}")
        if not 0 <= self.color < len(COLORS):
            raise ValueError(f"colour index must be 0..{len(COLORS) - 1}, got {self.color}")

    def to_dict(self) -> dict:
        return {"mode": self.mode, "brightness": self.brightness, "speed": self.speed,
                "direction": self.direction, "color": self.color}

    @classmethod
    def from_dict(cls, d: dict) -> "LightSettings":
        s = cls(mode=int(d.get("mode", 7)), brightness=int(d.get("brightness", 5)),
                speed=int(d.get("speed", 4)), direction=int(d.get("direction", 0)),
                color=int(d.get("color", 7)))
        s.validate()
        return s


def light_packet(s: LightSettings) -> bytes:
    s.validate()
    return build(CMD_SET_LIGHT, (s.mode - 1, s.brightness - 1, s.speed - 1, s.direction, s.color))


def status_request() -> bytes:
    return build(CMD_STATUS)


@dataclass
class Status:
    battery: int | None
    power_state: int
    raw: bytes = field(repr=False)

    @property
    def power_state_name(self) -> str:
        return POWER_STATES.get(self.power_state, f"unknown ({self.power_state})")

    @property
    def charging(self) -> bool:
        return self.power_state in (1, 3)


def is_reply(data: bytes) -> bool:
    return len(data) >= 5 and data[:4] == MAGIC


def parse_status(data: bytes) -> Status:
    if len(data) != PACKET_LEN:
        raise ProtocolError(f"status reply has length {len(data)}, expected {PACKET_LEN}")
    if not is_reply(data):
        raise ProtocolError(f"status reply lacks magic: {data[:8].hex(' ')}")
    battery = data[5] if data[5] <= 100 else None  # the vendor app ignores >100
    return Status(battery=battery, power_state=data[6], raw=bytes(data))


def rgb_chunks(leds: dict[int, tuple[int, int, int]] | list[tuple[int, int, int]],
               base: int) -> list[bytes]:
    """Serialise a per-LED colour table into the 6 chunk packets.

    `leds` maps LED index (0..107, the layout's vendor key_index) to (r, g, b);
    missing LEDs are black.
    """
    if base not in (CUSTOM_CHUNK_BASE, LIVE_CHUNK_BASE):
        raise ValueError("chunk base must be CUSTOM_CHUNK_BASE or LIVE_CHUNK_BASE")
    buf = bytearray(LED_COUNT * 3)
    items = leds.items() if isinstance(leds, dict) else enumerate(leds)
    for idx, rgb in items:
        if not 0 <= idx < LED_COUNT:
            raise ValueError(f"LED index {idx} out of range 0..{LED_COUNT - 1}")
        r, g, b = rgb
        for c in (r, g, b):
            if not 0 <= c <= 255:
                raise ValueError(f"colour component out of range: {rgb}")
        buf[idx * 3:idx * 3 + 3] = bytes((r, g, b))
    return [build(base + i, buf[i * CHUNK_DATA_LEN:(i + 1) * CHUNK_DATA_LEN])
            for i in range(CHUNK_COUNT)]


def custom_sequence(leds: dict[int, tuple[int, int, int]], brightness: int = 5) -> list[bytes]:
    """Store per-key colours on the keyboard (custom mode).

    Verified order: select custom mode -> 0x0B -> 10 ms -> the six F6..FB chunks.
    """
    s = LightSettings(mode=MODE_CUSTOM, brightness=brightness, speed=1,
                      direction=DIRECTION_RIGHT, color=COLOR_INDEX["white"])
    return [light_packet(s), build(CMD_CUSTOM_PREPARE)] + rgb_chunks(leds, CUSTOM_CHUNK_BASE)


def live_sequence(leds: dict[int, tuple[int, int, int]]) -> list[bytes]:
    """Frame packets for music/painting modes (mode 22 + 0x09 already sent)."""
    return rgb_chunks(leds, LIVE_CHUNK_BASE)


def live_begin_packet() -> bytes:
    s = LightSettings(mode=MODE_MUSIC, brightness=5, speed=1,
                      direction=DIRECTION_RIGHT, color=COLOR_INDEX["white"])
    return light_packet(s)


def sleep_time_packet(index: int) -> bytes:
    if not 0 <= index < len(SLEEP_TIMES):
        raise ValueError(f"sleep index must be 0..{len(SLEEP_TIMES) - 1}")
    return build(CMD_SLEEP_TIME, (index,))


def response_time_packet(index: int) -> bytes:
    if not 0 <= index < len(RESPONSE_TIMES):
        raise ValueError(f"response index must be 0..{len(RESPONSE_TIMES) - 1}")
    return build(CMD_RESPONSE_TIME, (index,))


def fn_switch_packet(enabled: bool) -> bytes:
    return build(CMD_FN_SWITCH, (1 if enabled else 0,))


def parse_hex_color(text: str) -> tuple[int, int, int]:
    t = text.strip().lstrip("#")
    if len(t) == 3:
        t = "".join(c * 2 for c in t)
    if len(t) != 6:
        raise ValueError(f"not a hex colour: {text!r}")
    v = int(t, 16)
    return (v >> 16) & 0xFF, (v >> 8) & 0xFF, v & 0xFF


def palette_rgb(index: int) -> tuple[int, int, int] | None:
    """RGB for a palette index, or None for 'rainbow' (host-drawn)."""
    if not 0 <= index < len(COLORS):
        raise ValueError(f"colour index out of range: {index}")
    return COLORS[index][1]
