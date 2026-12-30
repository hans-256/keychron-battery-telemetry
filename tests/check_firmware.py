"""Check the QMK image layout, suffix, CRC and telemetry markers offline."""
from pathlib import Path
import struct
import sys
import zlib

def check(image):
    data = image.read_bytes()
    # STM32F401, 64 KiB SRAM and 256 KiB flash on this build target.
    stack, reset = struct.unpack_from("<II", data)
    if not (0x20000000 < stack <= 0x20010000 and reset & 1 and
            0x08008000 <= (reset & ~1) < 0x08000000 + len(data) - 16 <= 0x08040000):
        raise ValueError("Unexpected STM32 vector or image size")
    if data[-14:-4] != bytes.fromhex("11df8304000155464410"):
        raise ValueError("Invalid STM32 DFU suffix")
    if (zlib.crc32(data[:-4]) ^ 0xffffffff) != int.from_bytes(data[-4:], "little"):
        raise ValueError("Invalid DFU CRC")
    if bytes.fromhex("34346009") not in data:
        raise ValueError("V6 Max ANSI USB identifiers not found")
    if b"\xa4V6B" not in data:
        raise ValueError("Telemetry marker missing; inspect compiler output")
    print(f"{image.name}: {len(data)} bytes, vectors / USB IDs / marker / DFU CRC OK")

if __name__ == "__main__":
    check(Path(sys.argv[1]))
