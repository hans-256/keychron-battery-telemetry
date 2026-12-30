#!/usr/bin/env bash
set -euo pipefail
base=$(cd "$(dirname "$0")" && pwd)
cd "${1:-$base/../qmk-build}"
patchfile="$base/v6-max-battery.patch"
if [[ $(git rev-parse HEAD) != 57e682caa0a821e6de1b589e6f983f266151ab02 ]]; then echo "Unexpected QMK revision" >&2; exit 1; fi
if git apply --reverse --check "$patchfile" 2>/dev/null; then
    echo "Patch already applied."
else
    git apply --check "$patchfile"
    git apply "$patchfile"
fi
missing=0
for tool in make qmk arm-none-eabi-gcc arm-none-eabi-objcopy arm-none-eabi-size gcc dfu-suffix; do
    command -v "$tool" || { echo "Missing $tool"; missing=1; }
done
for lib in chibios chibios-contrib printf; do
    [[ -n $(ls -A "lib/$lib" 2>/dev/null) ]] || { echo "Missing lib/$lib"; missing=1; }
done
cmp "$base/tests/v6_battery_report.h" keyboards/keychron/v6_max/v6_battery_report.h
(( missing == 0 )) || exit 1
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
host_test() {
    C_INCLUDE_PATH="${HOST_INCLUDE:-${C_INCLUDE_PATH:-}}" LIBRARY_PATH="${HOST_LIB:-${LIBRARY_PATH:-}}" \
        gcc ${HOST_LIB:+-L"${HOST_LIB%%:*}"} -std=c11 -Wall -Wextra -Werror \
        -I"$tmp" -Ikeyboards/keychron/v6_max "$base/tests/$1.c" -o "$tmp/$1"
    "$tmp/$1"
    echo "$1 OK"
}
touch "$tmp/keychron.h" "$tmp/keychron_raw_hid.h" "$tmp/raw_hid.h"
host_test test_report
host_test test_task
qmk hello
make keychron/v6_max/ansi_encoder:keychron
bin=keychron_v6_max_ansi_encoder_keychron.bin
test -s "$bin"
python3 "$base/tests/check_firmware.py" "$bin"
dfu-suffix -c "$bin"
sha256sum "$bin"
