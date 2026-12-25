# AK820 Studio

Lighting and per-key colour control for the **AJAZZ AK820 Max** (the tri-mode RGB board,
`1a2c:a036` over USB-C and `1a2c:8fff` over the 2.4 GHz dongle). Same shell and workflow as
Kumara RGB Studio, for a different keyboard.

- 16 built-in effects with brightness, speed, direction and 8 colours
- per-key painter on the real 75% layout (82 keys, right-hand column, knob), plus the
  side/edge LED slots the vendor layout does not map to a key
- lights off / on without losing your settings
- battery and charge state from the keyboard (command `0x0E`)
- profiles saved to a local JSON file
- dry-run mode that prints packets instead of sending them
- a probe that refuses to write to magnetic-switch (HE) boards, which speak a different
  protocol

## Run from source

```sh
python -m pip install -r requirements.txt
python ak820_studio.py
```

Python 3.10+ on Windows. No driver, no admin rights: the app opens the keyboard's vendor HID
collection (usage page `0xFF02`) with hidapi. The keyboard's typing interfaces are never
touched, so typing keeps working while the app runs.

## Build the Windows exe

```bat
build_windows.bat
```

That produces `dist\AK820Studio.exe` (one file, unsigned, so SmartScreen asks for
"More info" -> "Run anyway"). GitHub Actions does the same build on a Windows runner and
uploads the exe as an artifact (`.github/workflows/build-windows.yml`).

## Tests

```sh
python -m unittest discover -s tests -t .
```

38 tests, no hardware needed: packet construction against the documented protocol (including
the `07 06 04 03 00 00` static-red vector from a real hardware test log), LED serialisation
across the six chunks, status-reply parsing, the guard that refuses reset/macro commands, the
82-key layout and its LED map, profile round-trips, and the preview engine.

## What is verified and what is not

Verified on real AK820 Max hardware by the projects this app's protocol comes from
(see `THIRD_PARTY.md`): the 16 effects, brightness, speed, direction, the 8 colours, stored
per-key RGB with the correct LED map, live frames, and the battery/charge reply.

Built here from that documentation, but **not yet run against a physical keyboard**:

- the hidapi open path on Windows (Linux hidraw is what the reference projects tested)
- the exact hidapi write framing for this board on Windows (`report ID 0` prefix)
- key-to-LED map rendering against the actual board (the map itself is from the vendor layout
  file and was confirmed on hardware by ajazzctl)
- live mirroring at ~12 fps (the reference projects ran 20 fps)

Every command the app sends is on the verified list; nothing unverified is ever written.

## Limits worth knowing

- The keyboard cannot report its lighting or settings back. The app remembers what it sent in
  `%APPDATA%\AK820Studio\profiles.json`. Change lighting with Fn shortcuts and the app will not
  know.
- Bluetooth exposes no settings at all; use the cable or the dongle.
- The board is not VIA/QMK compatible, and the app does not touch firmware.
- Close the official AJAZZ driver while this app is running: one program at a time should talk
  to the keyboard.
- The on-screen preview is drawn by the app and approximates the keyboard's own animation.

## Layout of the code

```
ak820_studio.py            entry point
ak820studio/protocol.py    packet building/parsing, effect table, safety guard
ak820studio/devices.py     which USB IDs are supported, which are refused
ak820studio/transport.py   hidapi transport, dry-run transport, device probe
ak820studio/keyboard.py    high-level operations (effect, custom, off, live frames, status)
ak820studio/layout.py      82-key layout, LED indices, vendor geometry
ak820studio/preview.py     on-screen effect preview
ak820studio/profiles.py    local state and named profiles
ak820studio/ui/            theme, board widget, the three pages, the app shell
tests/                     unit tests (no hardware)
tools/dev_shot.py          renders each page to a PNG offscreen
```

## Credits

Protocol reverse engineering: [openajazz](https://github.com/shrey715/openajazz) (MIT) and
[ajazzctl](https://github.com/prasoondev/ajazz-linux) (MIT). See `THIRD_PARTY.md`.

Unofficial. Not affiliated with AJAZZ. "AJAZZ" and "AK820" are trademarks of their owner.
