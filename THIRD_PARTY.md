# Third-party work used by AK820 Studio

The AK820 Max speaks a vendor protocol that AJAZZ does not document. Everything in
`ak820studio/protocol.py` and the key-to-LED map in `ak820studio/layout.py` comes from two
MIT-licensed reverse-engineering projects. Credit belongs to them.

## openajazz — protocol specification

- Project: https://github.com/shrey715/openajazz (MIT)
- Used for: the HID transport details (usage page 0xFF02 / usage 2, 64-byte reports,
  `AA 55 CC 33` header), the command table (`0x04`, `0x07`, `0x09`, `0x0B`, `0x0C`, `0x0D`,
  `0x0E`, `0xF0`-`0xFB`), the effect list and colour palette, and the custom-colour packet
  order. Recovered from the vendor's `DeviceDriver.exe`.

## ajazzctl / ajazz-linux — hardware verification and layout

- Project: https://github.com/prasoondev/ajazz-linux (MIT)
- Used for: the hardware test log that confirms the lighting, per-key, live-frame and battery
  packets on a real AK820 Max Plus; the 82-key layout with HID usage codes, LED indices and
  vendor geometry (`ajazzctl/layout.py`); the "lights off = all-black custom map" approach.

## MIT license text (as it applies to the two projects above)

```
MIT License

Copyright (c) 2026 the openajazz and ajazzctl contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

AJAZZ and AK820 are trademarks of their owner. This project is unofficial and not affiliated
with or endorsed by AJAZZ.
