"""Read-only V6 Max battery receiver for the experimental firmware patch."""
from __future__ import annotations

import argparse
import os
from pathlib import Path
import tempfile
import time

VID = 0x3434
USB_PID = 0x0960
RECEIVER_PIDS = {0xD030, 0xD031}
TTL = 75
MAGIC = b"\xa4V6B\x01"
OUT = Path(os.getenv("TEMP") or tempfile.gettempdir()) / "HomeOfficeBattery" / "keychron.txt"


def decode(data):
    data = bytes(data)
    if len(data) == 33 and data[0] == 0:
        data = data[1:]
    if len(data) != 32 or data[:5] != MAGIC:
        return None
    pct = data[5]
    mv = int.from_bytes(data[6:8], "little")
    state = data[8]
    if pct > 100 or not 2500 <= mv <= 5000 or state > 2:
        return None
    if data[9:12] != bytes([4, 0x60, 0x09]) or any(data[12:]):
        return None
    return pct, mv, ("On battery", "Charging", "Plugged in / Not charging")[state]


def is_receiver(info):
    return (
        info.get("vendor_id") == VID
        and info.get("product_id") in RECEIVER_PIDS
        and info.get("usage_page") == 0xFF60
        and info.get("usage") == 0x61
    )


def current_state(samples, cable, receiver, now):
    fresh = [x for x in samples if 0 <= now - x[0] <= TTL]
    if fresh:
        _, (pct, mv, state) = max(fresh, key=lambda x: x[0])
        return "2.4 GHz", str(pct), str(mv), state
    if cable:
        return "USB cable detected", "", "", "Battery data unavailable"
    if receiver:
        return "Receiver connected", "", "", "Keyboard asleep / offline / no telemetry"
    return "Not connected", "", "", "No matching device"


def publish(state):
    connection, pct, mv, charging = state
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(
        f"updated={int(time.time())}\nconnection={connection}\npercent={pct}\n"
        f"millivolts={mv}\nstatus={charging}\n", encoding="ascii"
    )
    os.replace(tmp, OUT)


def run(hid):
    handles = {}
    samples = {}
    previous = None
    try:
        while True:
            enumeration_failed = False
            try:
                infos = hid.enumerate(VID, 0)
            except OSError:
                enumeration_failed = True
                infos = []
            cable = any(x["product_id"] == USB_PID for x in infos)
            candidates = {x["path"]: x for x in infos if is_receiver(x)}
            receiver = any(x["product_id"] in RECEIVER_PIDS for x in infos)
            for path in list(handles):
                if path not in candidates:
                    handles.pop(path).close()
                    samples.pop(path, None)
            for path in candidates:
                if path not in handles:
                    handle = hid.device()
                    try:
                        handle.open_path(path)
                        handle.set_nonblocking(1)
                        handles[path] = handle
                    except OSError:
                        handle.close()
            for path, handle in list(handles.items()):
                try:
                    for _ in range(32):
                        data = handle.read(64)
                        if not data:
                            break
                        result = decode(data)
                        if result is not None:
                            samples[path] = time.monotonic(), result
                except OSError:
                    handles.pop(path).close()
                    samples.pop(path, None)
            state = current_state(samples.values(), cable, receiver, time.monotonic())
            if enumeration_failed:
                state = ("HID error", "", "", "Enumeration failed")
            elif receiver and not handles and not cable:
                state = ("HID unavailable", "", "", "No readable vendor collection")
            try:
                publish(state)
            except OSError as exc:
                print(f"Status file not updated: {exc}", flush=True)
            if state != previous:
                print(" | ".join(x for x in state if x), flush=True)
                previous = state
            time.sleep(2)
    finally:
        for handle in handles.values():
            handle.close()
        publish(("Monitor stopped", "", "", "No live data"))


def probe(hid, seconds):
    """Count reports on the vendor interface without logging unrelated payloads."""
    paths = {i["path"] for i in hid.enumerate(VID, 0) if is_receiver(i)}
    if len(paths) != 1:
        raise SystemExit(f"Expected one matching receiver, found {len(paths)}")
    handle = hid.device()
    handle.open_path(paths.pop())
    try:
        start = time.monotonic()
        received = valid = 0
        print(f"Vendor HID open, listening for {seconds} s", flush=True)
        while time.monotonic() - start < seconds:
            data = handle.read(64, 500)
            if data:
                received += 1
                result = decode(data)
                if result is not None:
                    valid += 1
                    print(f"{time.monotonic()-start:.1f} s: {result}", flush=True)
        print(f"Vendor reports: {received}, valid V6 battery reports: {valid}")
    finally:
        handle.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--probe", type=int, metavar="SECONDS", help="Passively count vendor reports")
    mode.add_argument("--list", action="store_true", help="List Keychron HID interfaces only")
    args = parser.parse_args()
    try:
        import hid  # package: hidapi
    except ImportError:
        parser.exit(1, "Missing approved hidapi Python package. See README.\n")
    if args.probe is not None:
        if not 1 <= args.probe <= 3600:
            parser.error("--probe expects 1 to 3600 seconds")
        return probe(hid, args.probe)
    if args.list:
        for i in hid.enumerate(VID, 0):
            print(f"VID={i['vendor_id']:04X} PID={i['product_id']:04X} "
                  f"usage={i.get('usage_page', 0):04X}:{i.get('usage', 0):04X} "
                  f"{i.get('product_string') or ''}")
        return
    print(f"Read-only listener, status file: {OUT}", flush=True)
    try:
        run(hid)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
