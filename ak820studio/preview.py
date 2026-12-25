"""On-screen preview of the 16 effects.

This is a visual approximation drawn by the app, not a render of the
keyboard's own animation. It exists so a setting can be judged before it is
sent. Each generator returns {led_index: (r, g, b)}.
"""
from __future__ import annotations

import colorsys
import math

from . import layout, protocol as P

# normalised key centre, computed once
_CENTRES = {}
_x0, _y0, _x1, _y1 = layout.content_bounds()
for _k in layout.KEYS:
    cx = (_k.rect[0] + _k.rect[2] / 2 - _x0) / (_x1 - _x0)
    cy = (_k.rect[1] + _k.rect[3] / 2 - _y0) / (_y1 - _y0)
    _CENTRES[_k.led] = (cx, cy)


def _hsv(h: float, s: float, v: float) -> tuple[int, int, int]:
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0.0, min(1.0, s)), max(0.0, min(1.0, v)))
    return int(r * 255), int(g * 255), int(b * 255)


def _base_rgb(settings: P.LightSettings) -> tuple[int, int, int] | None:
    return P.palette_rgb(settings.color)


def _rainbow_at(x: float) -> tuple[int, int, int]:
    return _hsv(x, 1.0, 1.0)


def _colour(settings: P.LightSettings, x: float) -> tuple[int, int, int]:
    rgb = _base_rgb(settings)
    return rgb if rgb else _rainbow_at(x)


def _scale(rgb: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    factor = max(0.0, min(1.0, factor))
    return tuple(int(c * factor) for c in rgb)  # type: ignore[return-value]


def frame(effect_key: str, settings: P.LightSettings, t: float,
          custom: dict[int, tuple[int, int, int]] | None = None) -> dict[int, tuple[int, int, int]]:
    """One preview frame at time t (seconds)."""
    if effect_key == "custom":
        return dict(custom or {})

    bright = settings.brightness / 5.0
    speed = 0.35 + settings.speed / 5.0 * 1.4
    flip = -1.0 if settings.direction == P.DIRECTION_LEFT else 1.0
    out: dict[int, tuple[int, int, int]] = {}

    for led, (x, y) in _CENTRES.items():
        dx = (x - 0.5) * flip + 0.5           # mirrored when direction = left
        value = 1.0
        colour = _colour(settings, x)

        if effect_key == "static":
            value = 1.0
        elif effect_key == "breathing":
            value = 0.25 + 0.75 * (0.5 + 0.5 * math.sin(2 * math.pi * t * speed * 0.5))
        elif effect_key == "spectrum":
            colour = _hsv(t * speed * 0.25 + x * 0.6, 1.0, 1.0)
        elif effect_key == "ripple-lr":
            value = 0.15 + 0.85 * (0.5 + 0.5 * math.sin(2 * math.pi * (x * 2.2 - t * speed)))
        elif effect_key == "ripple-ud":
            value = 0.15 + 0.85 * (0.5 + 0.5 * math.sin(2 * math.pi * (y * 2.2 - t * speed)))
        elif effect_key == "cross":
            d = math.hypot(x - 0.5, y - 0.5)
            value = 0.1 + 0.9 * (0.5 + 0.5 * math.sin(2 * math.pi * (d * 3.0 - t * speed)))
        elif effect_key == "starry":
            seed = (led * 2654435761) & 0xFFFFFFFF
            phase = (seed % 1000) / 1000.0
            twinkle = 0.5 + 0.5 * math.sin(2 * math.pi * (t * speed * 0.7 + phase))
            value = twinkle ** 3
        elif effect_key == "kaleidoscope":
            mx = abs(x - 0.5) * 2
            colour = _hsv(mx * 0.5 + y * 0.3 + t * speed * 0.2, 1.0, 1.0)
        elif effect_key == "key-breathing":
            phase = (led % 17) / 17.0
            value = 0.2 + 0.8 * (0.5 + 0.5 * math.sin(2 * math.pi * (t * speed * 0.6 + phase)))
        elif effect_key == "scroll":
            colour = _hsv((x + y) * 0.5 + t * speed * 0.15, 1.0, 1.0)
            value = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * (x * 3 - t * speed)))
        elif effect_key == "top-bottom":
            top = y < 0.4
            pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t * speed * 0.5)
            value = pulse if top else 1.0 - pulse
        elif effect_key == "rain":
            col = int(round(x * 13))
            phase = ((col * 37) % 100) / 100.0
            drop = (t * speed * 0.45 + phase) % 1.0
            value = max(0.0, 1.0 - abs(y - drop) * 6)
        elif effect_key == "windmill":
            angle = math.atan2(y - 0.5, x - 0.5) / (2 * math.pi) + t * speed * 0.25
            colour = _hsv(angle, 1.0, 1.0)
        elif effect_key == "sine":
            value = 0.2 + 0.8 * (0.5 + 0.5 * math.sin(2 * math.pi * (x * 1.6 + t * speed)))
        elif effect_key == "galloping":
            phase = (x * 1.4 - t * speed) % 1.0
            value = 0.1 + 0.9 * max(0.0, 1.0 - phase * 3)
        elif effect_key == "ejection":
            d = abs(x - 0.5) * 2
            value = 0.1 + 0.9 * (0.5 + 0.5 * math.sin(2 * math.pi * (d * 1.6 - t * speed)))
        else:
            value = 1.0

        out[led] = _scale(colour, value * bright)

    for led in layout.SIDE_LEDS:
        out[led] = _scale(_colour(settings, 0.5), bright * (0.5 + 0.5 * math.sin(2 * math.pi * t * speed * 0.5)))
    return out
