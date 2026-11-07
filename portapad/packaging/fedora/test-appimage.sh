#!/usr/bin/env bash
set -Eeuo pipefail
SCRIPT_DIR="$(CDPATH= cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROGRAM_ROOT="$(CDPATH= cd -- "$SCRIPT_DIR/../.." && pwd)"
VERSION="1.1.2"
ARCH_RAW="${ARCH:-$(uname -m)}"
case "$ARCH_RAW" in x86_64) ARCH=x86_64 ;; aarch64|arm64) ARCH=aarch64 ;; *) echo "Unsupported architecture: $ARCH_RAW" >&2; exit 2 ;; esac
IMAGE="${1:-$PROGRAM_ROOT/dist/Portapad-${VERSION}-${ARCH}.AppImage}"
[[ -x "$IMAGE" ]] || { echo "AppImage not found or not executable: $IMAGE" >&2; exit 2; }

run_gui() {
    local theme="$1"
    local output
    output="$(QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
        "$IMAGE" --appimage-extract-and-run --appimage-theme="$theme" --portapad-smoke-test 2>&1)"
    printf '%s\n' "$output"
    grep -Fq 'GUI smoke test passed.' <<<"$output" \
        || { echo "GUI smoke test failed for theme: $theme" >&2; exit 1; }
}

run_pdf_join() {
    local output
    output="$(QT_QPA_PLATFORM=offscreen "$IMAGE" --appimage-extract-and-run --portapad-pdf-join-self-test 2>&1)"
    [[ "$output" == PDF\ join\ self-test\ passed* ]] || { printf '%s\n' "$output" >&2; exit 1; }
}

run_version() {
    local theme="$1"
    local output
    output="$(QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
        "$IMAGE" --appimage-extract-and-run --appimage-theme="$theme" --version 2>&1)"
    [[ "$output" == "Portapad ${VERSION}" ]] \
        || { printf 'Unexpected version output for %s: %s\n' "$theme" "$output" >&2; exit 1; }
}

for theme in system dark light; do
    run_gui "$theme"
    run_version "$theme"
done
if [[ -f "$IMAGE.sha256" ]]; then
    (cd "$(dirname -- "$IMAGE")" && sha256sum -c "$(basename -- "$IMAGE.sha256")")
fi
printf 'Portapad AppImage GUI/version smoke tests passed (system/dark/light).\n'

run_pdf_join
