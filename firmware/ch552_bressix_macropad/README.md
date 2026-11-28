# CH552 bressix MacroPad

Firmware adaptation for a generic CH552G-based USB MacroPad with six keys, six RGB LEDs and a rotary encoder.

## Overview

This project is based on [CH552-MacroPad-plus](https://github.com/wagiminator/CH552-MacroPad-plus) by Stefan Wagner (Wagiminator).

The original firmware was designed for different hardware and required modifications to operate on this particular PCB.

An Arduino-based implementation using CH55xDuino was also attempted but abandoned after repeated firmware and USB enumeration issues. The native SDCC implementation was retained.

![Assembled MacroPad](docs/ch552_board_01.jpg)

## Hardware

- MCU: CH552G
- Six mechanical keys with hot-swap sockets
- Six addressable RGB LEDs (GRB)
- Rotary encoder with push button
- USB-C connector and USB HID interface

### PCB photographs

![MacroPad without top cover](docs/ch552_board_02.jpg)

![PCB without switches](docs/ch552_board_03.jpg)

![PCB underside](docs/ch552_board_04.jpg)

### GPIO mapping

| Function | GPIO |
|---|---|
| KEY1 | P1.1 |
| KEY2 | P1.7 |
| KEY3 | P1.6 |
| KEY4 | P1.5 |
| KEY5 | P1.4 |
| KEY6 | P3.2 |
| Encoder A | P3.1 |
| Encoder B | P3.0 |
| Encoder SW | P3.3 |
| NeoPixel | P3.4 |

### Key layout

```text
+---+---+---+    -------
| 1 | 2 | 3 |   /       \
+---+---+---+  | Encoder |
| 4 | 5 | 6 |   \       /
+---+---+---+    -------
```

## Firmware modifications

The following changes were introduced during hardware adaptation and testing:

- GPIO assignments adapted to the target PCB.
- NeoPixel count reduced from 18 to 6.
- USB manufacturer and product strings customized.
- Custom key macros.
- HID report descriptor and transmission adjustments.
- HID actions prioritized over NeoPixel updates for keys 1 and 2.

Some USB-related changes were introduced experimentally during troubleshooting. Their individual necessity has not been established.

## USB identification

| Parameter | Value |
|---|---|
| VID | 1189 |
| PID | 8890 |
| Manufacturer | bressix |
| Product | MacroPad |
| Serial | CH552xHID |

## Firmware customization

Key and encoder actions are defined in:

`firmware/macropad_plus.c`

Hardware configuration is defined in:

`firmware/src/config.h`

## Compilation

The firmware uses the SDCC toolchain and a 16 MHz internal clock.

Required tools:

- SDCC
- GNU Make
- GNU objcopy

From the repository root:

```bash
cd firmware
make bin
```

The resulting binary is `macropad_plus.bin`.

A recovered firmware binary is included in this repository.

## Flashing

The CH552 native USB bootloader can be accessed using the hardware recovery procedure described below.

Using ch55xtool:

```bash
sudo ch55xtool -f firmware/macropad_plus.bin -r -v
```

The command above assumes execution from the repository root.

Disconnect and reconnect the device normally after flashing.

## Bootloader recovery

If the device stops enumerating after flashing, the native USB bootloader can be entered directly through the PCB.

![CH552G and SW2 footprint](docs/ch552_board_05.jpg)

With USB disconnected:

1. Temporarily bridge the upper SW2 pad (USB D+, pin 12) to pin 16 (V33).
2. Connect the USB cable while maintaining the bridge.
3. Remove the bridge after bootloader enumeration.

![Hardware bootloader recovery](docs/curto_ch552_anti-brick.jpg)

The bootloader should enumerate as:

```text
4348:55e0 WinChipHead
```

This procedure was physically validated on the target PCB.

Avoid applying USB VBUS (5 V) directly to D+.

## Project status

This repository is provided as a reference for this specific hardware.

It is not an actively maintained firmware platform. No further architectural development or Arduino migration is planned.

USB enumeration of the recovered SDCC firmware has been confirmed under Linux. Full functional and Windows compatibility testing remains pending.

## Credits and license

Original project:

- Stefan Wagner (Wagiminator)
- https://github.com/wagiminator/CH552-MacroPad-plus

Hardware adaptation and testing:

- bressix LABs

Original source code attribution and licensing are retained. See LICENSE.
