# Keychron battery telemetry

**v0.1.0-alpha · Source only · Keychron V6 Max ANSI US with knob**

See the keyboard's estimated charge and charging state in Windows over
the original 2.4 GHz receiver. The patch sends a 32-byte report about every
30 seconds during an active connection. The Windows listener only reads
the vendor HID collection. It never requests keystrokes or wakes the keyboard.
A standalone [Rainmeter example](rainmeter/KeychronBattery) is included.

**This requires custom keyboard firmware.** The listener alone cannot make
stock firmware send these reports. The receiver keeps its original firmware.
This is an independent community experiment.

## Hardware evidence

| Item | Result |
| --- | --- |
| Keyboard | One V6 Max ANSI knob, USB `3434:0960`, original firmware 1.1.2 |
| Receiver | Keychron Link `3434:D030`, usage page `FF60`, usage `0061` |
| Before the patch | No vendor reports during a 95-second observation |
| After the patch | Four valid reports at 9.5, 39.5, 69.5 and 99.5 seconds during a 100-second observation |
| USB power while still in 2.4 GHz mode | Changed from On battery to Charging, including at a displayed 100% |
| Configuration | Four layers, encoder assignments, layout and empty macro buffer matched before and after flashing. Typing worked with the original pairing. |

Windows 11 and an integrated Rainmeter widget were tested on the physical
setup. The standalone example has Lua tests. Receiver D031 is recognized by
the filter but untested. Other boards, ISO, JIS, Bluetooth and wired-only
telemetry are outside this release. Long-term battery impact, sleep/wake,
low-battery behavior and reconnection after docking need more testing.

## Before flashing

- Check the exact model and layout. Never flash this image to a receiver,
  wireless module, plain V6, or another keyboard variant.
- Save your VIA layout, encoder mappings and macros. QMK can reset VIA
  settings when the firmware build date changes. Record lighting preferences.
- Obtain the [manufacturer's V6 Max Knob Version ANSI firmware and recovery instructions](https://www.keychron.com/pages/firmware-and-json-files-of-the-keychron-qmk-v-and-v-max-series-keyboards)
  before starting. Keep a second keyboard available. An interrupted or
  incompatible flash can leave the keyboard unusable until USB recovery.
- **Upstream VIA warning.** The pinned Keychron build enables
  [VIA_INSECURE](https://github.com/Keychron/qmk_firmware/blob/57e682caa0a821e6de1b589e6f983f266151ab02/keyboards/keychron/common/keychron_common.mk#L1).
  QMK warns that applications with VIA access can read the key matrix.
  The patch leaves this setting unchanged. Consider this before installing
  the firmware, particularly on a managed computer.

## Build on Ubuntu or WSL

From the repository root, with Git and Python 3 available, run the following
in Bash. The scripts use a separate sibling directory named `qmk-build`.
They apply the patch in that checkout and do not flash any device.

```bash
sudo apt-get update
sudo apt-get install -y --no-install-recommends build-essential gcc-arm-none-eabi binutils-arm-none-eabi libnewlib-arm-none-eabi python3-venv libhidapi-hidraw0 dfu-util lua5.1
./prepare-qmk.sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install qmk==1.2.0 -r ../qmk-build/requirements.txt
export QMK_HOME="$(realpath ../qmk-build)"
python -m unittest discover -s tests -v
lua5.1 tests/widget.lua
./build.sh
```

The [pinned Keychron 2025q3 revision](https://github.com/Keychron/qmk_firmware/tree/57e682caa0a821e6de1b589e6f983f266151ab02)
and its submodules build as `keychron/v6_max/ansi_encoder:keychron`.
The output is `../qmk-build/keychron_v6_max_ansi_encoder_keychron.bin`.
The build checks the report encoder, simulated task, image layout, telemetry
marker and DFU CRC. A successful build alone cannot verify radio operation.
The build timestamp changes the file hash.

Use the manufacturer's USB DFU procedure linked above with the appropriate
keyboard image. Keep the cable connected throughout the write. To roll back,
use the official ANSI knob image and restore your settings if necessary.

## Windows listener

In PowerShell, from the project directory, create a separate Windows
environment. The Windows package is `hidapi` and the Python import is `hid`.

```powershell
py -3 -m venv .venv-win
.\.venv-win\Scripts\python.exe -m pip install hidapi==0.16.0
.\.venv-win\Scripts\python.exe keychron_monitor.py --list
.\.venv-win\Scripts\python.exe keychron_monitor.py --probe 100
.\.venv-win\Scripts\python.exe keychron_monitor.py
```

Select 2.4 GHz and type normally. The probe prints only valid battery data
and report counts. Run one continuous listener. For automatic start, create
a shortcut in `shell:startup` pointing to the Windows environment's
`pythonw.exe` with the full quoted path of `keychron_monitor.py` as its argument.
Remove the shortcut and stop the listener to disable it.

Copy `rainmeter/KeychronBattery` into your Rainmeter Skins directory, refresh
Rainmeter and load `KeychronBattery.ini`. Other applications can consume the
same atomic status file at `%TEMP%\\HomeOfficeBattery\\keychron.txt`.

```ini
updated=1798635600
connection=2.4 GHz
percent=100
millivolts=4136
status=On battery
```

The listener refreshes the file every two seconds. The Unix timestamp
is the file heartbeat. Battery fields expire after 75 seconds without a
valid report. The widget hides values when the heartbeat is over 10 seconds
old. Receiver presence alone cannot distinguish sleep, power-off and missing
telemetry. Keep the switch in 2.4 GHz mode to see charging over USB power.

## Report format

| Zero-based bytes | Meaning |
| --- | --- |
| 0–4 | `A4 56 36 42 01` signature and protocol version |
| 5 | 0–100 percent, estimated from QMK voltage |
| 6–7 | Millivolts, little endian |
| 8 | 0 battery, 1 charging, 2 external power without charging indication |
| 9–11 | `04 60 09` transport and ANSI product ID |
| 12–31 | Reserved, all zero |

The charging pin and the voltage estimate are independent. QMK can display
100% from 4100 mV while charging continues. This is not a calibrated gauge.
The task needs a sample no older than ten seconds, skips critical low battery
and never adds a polling or wake command.

## Feedback and license

Please report your exact keyboard layout, receiver PID, firmware version,
observed intervals and sleep/wake behavior in an issue. Omit serial numbers,
personal paths, raw HID dumps, macros and device backups.

GPL-2.0-or-later. See [LICENSE](LICENSE). Upstream copyright notices apply.
