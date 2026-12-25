"""Local state and named profiles.

The keyboard cannot report its lighting back, so this file is the only record
of what the app last sent. If the lighting is changed with the keyboard's own
Fn shortcuts, this record goes stale - that is a limit of the hardware.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from . import protocol as P

APP_DIR_NAME = "AK820Studio"
STATE_FILE = "profiles.json"


def data_dir() -> Path:
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / APP_DIR_NAME


def _clean_custom(custom: dict) -> dict[int, tuple[int, int, int]]:
    out: dict[int, tuple[int, int, int]] = {}
    for k, v in (custom or {}).items():
        try:
            led = int(k)
            r, g, b = (int(c) for c in v)
        except (TypeError, ValueError):
            continue
        if 0 <= led < 108 and all(0 <= c <= 255 for c in (r, g, b)):
            out[led] = (r, g, b)
    return out


class Store:
    def __init__(self, path: Path | None = None):
        self.path = path or (data_dir() / STATE_FILE)
        self.data: dict = {"settings": P.LightSettings().to_dict(),
                           "custom": {}, "lights_off": False, "profiles": {}}
        self.load()

    # -- persistence -------------------------------------------------------
    def load(self) -> None:
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return
        if isinstance(raw, dict):
            self.data["settings"] = raw.get("settings") or self.data["settings"]
            self.data["custom"] = raw.get("custom") or {}
            self.data["lights_off"] = bool(raw.get("lights_off", False))
            self.data["profiles"] = raw.get("profiles") or {}

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(self.data, indent=2, sort_keys=True)
        with tempfile.NamedTemporaryFile("w", delete=False, dir=self.path.parent,
                                         encoding="utf-8", suffix=".tmp") as fh:
            fh.write(payload)
            tmp = fh.name
        os.replace(tmp, self.path)

    # -- current state -----------------------------------------------------
    @property
    def settings(self) -> P.LightSettings:
        try:
            return P.LightSettings.from_dict(self.data["settings"])
        except (ValueError, KeyError, TypeError):
            return P.LightSettings()

    @settings.setter
    def settings(self, value: P.LightSettings) -> None:
        self.data["settings"] = value.to_dict()

    @property
    def custom(self) -> dict[int, tuple[int, int, int]]:
        return _clean_custom(self.data.get("custom") or {})

    @custom.setter
    def custom(self, value: dict[int, tuple[int, int, int]]) -> None:
        self.data["custom"] = {str(k): list(v) for k, v in sorted(value.items())}

    @property
    def lights_off(self) -> bool:
        return bool(self.data.get("lights_off"))

    @lights_off.setter
    def lights_off(self, value: bool) -> None:
        self.data["lights_off"] = bool(value)

    def remember(self, settings: P.LightSettings | None = None,
                 custom: dict[int, tuple[int, int, int]] | None = None) -> None:
        if settings is not None:
            self.settings = settings
        if custom is not None:
            self.custom = custom
        self.save()

    # -- named profiles ----------------------------------------------------
    def names(self) -> list[str]:
        return sorted(self.data.get("profiles", {}))

    def save_profile(self, name: str) -> None:
        name = name.strip()
        if not name:
            raise ValueError("profile name is empty")
        self.data.setdefault("profiles", {})[name] = {
            "settings": self.data["settings"],
            "custom": self.data.get("custom") or {},
        }
        self.save()

    def load_profile(self, name: str) -> tuple[P.LightSettings, dict[int, tuple[int, int, int]]]:
        profile = self.data.get("profiles", {}).get(name)
        if not profile:
            raise KeyError(name)
        settings = P.LightSettings.from_dict(profile.get("settings") or {})
        return settings, _clean_custom(profile.get("custom") or {})

    def delete_profile(self, name: str) -> None:
        self.data.get("profiles", {}).pop(name, None)
        self.save()
