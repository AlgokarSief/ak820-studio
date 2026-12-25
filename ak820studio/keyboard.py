"""High-level keyboard operations, built only from verified packets."""
from __future__ import annotations

from . import protocol as P
from .transport import Transport, TransportError, open_keyboard


class Keyboard:
    def __init__(self, transport: Transport):
        self.transport = transport
        self.last_settings: P.LightSettings | None = None

    # -- lifecycle ---------------------------------------------------------
    @classmethod
    def open(cls, dry_run: bool = False, log=None) -> tuple["Keyboard", object]:
        transport, ident = open_keyboard(dry_run=dry_run, log=log)
        return cls(transport), ident

    @property
    def connected(self) -> bool:
        return self.transport.connected

    @property
    def is_dry_run(self) -> bool:
        return self.transport.name == "dry run"

    def close(self) -> None:
        self.transport.close()

    # -- writes ------------------------------------------------------------
    def apply_effect(self, settings: P.LightSettings) -> None:
        self.transport.write(P.light_packet(settings))
        self.last_settings = settings

    def apply_custom(self, leds: dict[int, tuple[int, int, int]], brightness: int = 5) -> None:
        for packet in P.custom_sequence(leds, brightness):
            self.transport.write(packet)
        self.last_settings = P.LightSettings(
            mode=P.MODE_CUSTOM, brightness=brightness, speed=1,
            direction=P.DIRECTION_RIGHT, color=P.COLOR_INDEX["white"])

    def lights_off(self) -> None:
        """The firmware has no off command; an all-black custom map is the way."""
        self.apply_custom({}, brightness=1)

    def begin_live(self) -> None:
        self.transport.write(P.live_begin_packet())
        self.transport.write(P.build(P.CMD_STREAM_BEGIN))

    def send_live_frame(self, leds: dict[int, tuple[int, int, int]]) -> None:
        for packet in P.live_sequence(leds):
            self.transport.write(packet)

    # -- reads -------------------------------------------------------------
    def status(self) -> P.Status | None:
        try:
            self.transport.write(P.status_request())
        except TransportError:
            raise
        reply = self.transport.read(500)
        if reply is None:
            return None
        try:
            return P.parse_status(reply)
        except P.ProtocolError:
            return None
