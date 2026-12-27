#!/usr/bin/env python3
import hid

VID = 0x1a2c
PID = 0x4984

for dev in hid.enumerate(VID, PID):
    if dev["interface_number"] == 0:
        d = hid.device()
        d.open_path(dev["path"])
        # Blanks the LCD segments before suspend
        payload = [0x07, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x07] + [0x00] * 55
        d.write(payload)
        d.close()
        break
