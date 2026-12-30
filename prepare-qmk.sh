#!/usr/bin/env bash
# Fetch a separate tree. Never reset an existing checkout.
set -euo pipefail
cd "$(dirname "$0")"
src="${1:-../qmk-build}"
rev=57e682caa0a821e6de1b589e6f983f266151ab02
url=https://github.com/Keychron/qmk_firmware.git
if [[ ! -e "$src" ]]; then
    git init -q "$src"
    git -C "$src" remote add origin "$url"
fi
[[ -d "$src/.git" && $(git -C "$src" remote get-url origin) == "$url" ]] || {
    echo "Expected a dedicated Keychron QMK checkout" >&2
    exit 1
}
if ! git -C "$src" rev-parse --verify HEAD >/dev/null 2>&1; then
    git -C "$src" fetch --depth 1 origin "$rev"
    git -C "$src" checkout --detach "$rev"
fi
[[ $(git -C "$src" rev-parse HEAD) == "$rev" ]] || {
    echo "Unexpected QMK revision" >&2
    exit 1
}
git -C "$src" submodule update --init --recursive --depth 1
