#!/usr/bin/env bash
set -Eeuo pipefail
umask 022

# Portapad Fedora AppImage builder.
# Deliberately non-privileged: no sudo, su, pkexec, dnf or other system-package
# installation is performed. Python build dependencies live only in the
# isolated build virtualenv; missing host tools are reported and the build stops.
#
# This keeps Portapad's PDF-specific bundle/theme checks while incorporating
# the current Suite Pythoine generic build hygiene and provenance model.

APP_NAME="Portapad"
APP_ID="portapad"
APP_VERSION="1.1.2"
DESKTOP_ID="io.github.brunonlinespace.portapad"

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
PROJECT_ROOT="$(cd -- "${SCRIPT_DIR}/../../.." && pwd -P)"
PROGRAM_ROOT="${PROJECT_ROOT}/portapad"
SOURCE_ENTRY="${PROJECT_ROOT}/main.py"
PUBLIC_README="${PROJECT_ROOT}/README.md"
COMPONENT_MANIFEST="${PROJECT_ROOT}/suite-pythoine-component.json"
SOURCE_FILE="${PROGRAM_ROOT}/portapad.py"
SOURCE_MANIFEST="${PROGRAM_ROOT}/SOURCE_MANIFEST.sha256"
RUNTIME_REQUIREMENTS="${PROGRAM_ROOT}/requirements.txt"
PDF_JOIN_REQUIREMENTS="${PROGRAM_ROOT}/requirements-optional-pdf-join.txt"
PDF_JOIN_SOURCE="${PROGRAM_ROOT}/pdf_join.py"
ASSET_DIR="${PROGRAM_ROOT}/assets/icons"
DOCS_DIR="${PROGRAM_ROOT}/docs"
APPIMAGE_PAYLOAD="${PROGRAM_ROOT}/packaging/appimage"
PYINSTALLER_SPEC="${PROGRAM_ROOT}/packaging/pyinstaller/portapad.spec"
BUILD_REQUIREMENTS="${PROGRAM_ROOT}/packaging/pyinstaller/build-requirements.txt"
QA_RUNNER="${PROGRAM_ROOT}/qa/run-qa.sh"

HOST_ARCH_RAW="$(uname -m)"
case "$HOST_ARCH_RAW" in
    x86_64) HOST_ARCH="x86_64" ;;
    aarch64|arm64) HOST_ARCH="aarch64" ;;
    *) printf 'Error: unsupported build architecture: %s\n' "$HOST_ARCH_RAW" >&2; exit 2 ;;
esac
ARCH="${ARCH:-$HOST_ARCH}"

FEDORA_RELEASE="unknown"
HOST_NAME="unknown Linux"
OS_ID="unknown"
if [[ -r /etc/os-release ]]; then
    mapfile -d '' -t OS_RELEASE_VALUES < <(
        set +u
        # shellcheck disable=SC1091
        source /etc/os-release
        printf '%s\0%s\0%s\0' "${ID:-unknown}" "${VERSION_ID:-unknown}" "${PRETTY_NAME:-unknown Linux}"
    )
    OS_ID="${OS_RELEASE_VALUES[0]:-unknown}"
    FEDORA_RELEASE="${OS_RELEASE_VALUES[1]:-unknown}"
    HOST_NAME="${OS_RELEASE_VALUES[2]:-unknown Linux}"
fi

BUILD_ROOT="${BUILD_ROOT:-${PROGRAM_ROOT}/build/appimage-fedora${FEDORA_RELEASE}-${ARCH}}"
VENV="${BUILD_ROOT}/venv"
PYI_WORK="${BUILD_ROOT}/pyinstaller-work"
PYI_DIST="${BUILD_ROOT}/pyinstaller-dist"
APPDIR="${BUILD_ROOT}/Portapad.AppDir"
SMOKE_HOME="${BUILD_ROOT}/smoke-home"
DIST_DIR="${OUTPUT_DIR:-${PROGRAM_ROOT}/dist}"
CACHE_DIR="${XDG_CACHE_HOME:-${HOME}/.cache}/portapad-appimage-tools"
APPIMAGE="${DIST_DIR}/${APP_NAME}-${APP_VERSION}-${ARCH}.AppImage"
SHA_FILE="${APPIMAGE}.sha256"
BUILD_INFO="${DIST_DIR}/${APP_NAME}-${APP_VERSION}-${ARCH}.build-info.txt"
PYTHON_LOCK="${DIST_DIR}/${APP_NAME}-${APP_VERSION}-${ARCH}.build-python-lock.txt"
APPIMAGETOOL_RESOLVED=""
MAX_TOOL_BYTES=$((200 * 1024 * 1024))

export PYTHONDONTWRITEBYTECODE=1

log() { printf '\n==> %s\n' "$*"; }
die() { printf 'Error: %s\n' "$*" >&2; exit 1; }
require_file() { [[ -f "$1" ]] || die "Missing file: $1"; }

validate_build_root() {
    local allowed_root resolved_root
    allowed_root="$(readlink -m -- "${PROGRAM_ROOT}/build")"
    resolved_root="$(readlink -m -- "$BUILD_ROOT")"
    [[ "$resolved_root" != "$allowed_root" ]] \
        || die "BUILD_ROOT must be a child directory beneath ${allowed_root}; refusing to remove the build root itself."
    case "$resolved_root" in
        "$allowed_root"/*) ;;
        *) die "Unsafe BUILD_ROOT outside ${allowed_root}: ${resolved_root}" ;;
    esac
}

clean_source_python_caches() {
    while IFS= read -r -d '' cache_dir; do
        rm -rf -- "$cache_dir"
    done < <(
        find "$PROJECT_ROOT" \
            \( -path "$PROJECT_ROOT/.git" \
               -o -path "$PROJECT_ROOT/.venv" \
               -o -path "$PROJECT_ROOT/venv" \
               -o -path "$PROGRAM_ROOT/build" \
               -o -path "$PROGRAM_ROOT/dist" \) -prune \
            -o -type d -name '__pycache__' -print0
    )
    while IFS= read -r -d '' bytecode_file; do
        rm -f -- "$bytecode_file"
    done < <(
        find "$PROJECT_ROOT" \
            \( -path "$PROJECT_ROOT/.git" \
               -o -path "$PROJECT_ROOT/.venv" \
               -o -path "$PROJECT_ROOT/venv" \
               -o -path "$PROGRAM_ROOT/build" \
               -o -path "$PROGRAM_ROOT/dist" \) -prune \
            -o -type f \( -name '*.pyc' -o -name '*.pyo' \) -print0
    )
}

cleanup() {
    rm -rf "$SMOKE_HOME"
    clean_source_python_caches
}
trap cleanup EXIT

check_non_privileged_policy() {
    if grep -Eq '^[[:space:]]*(sudo|dnf|pkexec|su)([[:space:]]|$)' "$0"; then
        die "Privilege-elevation or host-package-install command detected in builder."
    fi
}

check_host_prerequisites() {
    log "Checking non-privileged host prerequisites"
    local missing=() command_name
    for command_name in python3 bash timeout sha256sum od stat find grep cp ln chmod install mktemp \
        rm mkdir mv tr awk cut date uname readlink sort env wc; do
        command -v "$command_name" >/dev/null 2>&1 || missing+=("$command_name")
    done
    if ! command -v curl >/dev/null 2>&1 && ! command -v wget >/dev/null 2>&1; then
        missing+=("curl-or-wget")
    fi
    if ((${#missing[@]})); then
        die "Missing required host command(s): ${missing[*]}. The builder will not install system packages; provide them and rerun."
    fi
    python3 - <<'PYVENV' >/dev/null 2>&1 || \
        die "This Python cannot create virtual environments. Provide Python with venv/ensurepip support and rerun."
import ensurepip, venv
PYVENV
}

check_inputs() {
    validate_build_root
    if (( EUID == 0 )) && [[ "${PORTAPAD_ALLOW_ROOT_BUILD:-0}" != "1" ]]; then
        die "Do not run the Portapad AppImage builder with sudo/root."
    fi
    case "$ARCH" in x86_64|aarch64) ;; *) die "Unsupported AppImage architecture: ${ARCH}" ;; esac
    [[ "$ARCH" == "$HOST_ARCH" ]] || die "Requested ${ARCH}, but host is ${HOST_ARCH_RAW}; cross-building is unsupported."
    if [[ "$OS_ID" != "fedora" || ! "$FEDORA_RELEASE" =~ ^(43|44)$ ]]; then
        if [[ "${PORTAPAD_ALLOW_UNSUPPORTED_HOST:-0}" != "1" ]]; then
            die "Validated for Fedora 43/44. Detected ${HOST_NAME}. Set PORTAPAD_ALLOW_UNSUPPORTED_HOST=1 only for intentional testing."
        fi
        printf 'Warning: continuing on unsupported host: %s\n' "$HOST_NAME" >&2
    fi

    for path in \
        "$SOURCE_ENTRY" "$PUBLIC_README" "$COMPONENT_MANIFEST" "$SOURCE_FILE" "$SOURCE_MANIFEST" "$RUNTIME_REQUIREMENTS" \
        "$PDF_JOIN_REQUIREMENTS" "$PDF_JOIN_SOURCE" \
        "$BUILD_REQUIREMENTS" "$QA_RUNNER" "$PYINSTALLER_SPEC" \
        "${PROGRAM_ROOT}/README.md" "${PROGRAM_ROOT}/LICENSE" \
        "${DOCS_DIR}/CHANGELOG.md" "${DOCS_DIR}/TEST_CHECKLIST.md" \
        "${DOCS_DIR}/SECURITY_AND_OPTIMISATION_REVIEW.md" \
        "${ASSET_DIR}/portapad.png" "${ASSET_DIR}/portapad.svg" "${ASSET_DIR}/portapad.ico" \
        "${APPIMAGE_PAYLOAD}/AppRun" "${APPIMAGE_PAYLOAD}/portapad.desktop" \
        "${APPIMAGE_PAYLOAD}/portapad.png" "${APPIMAGE_PAYLOAD}/portapad.svg" \
        "${APPIMAGE_PAYLOAD}/io.github.brunonlinespace.portapad.metainfo.xml" \
        "${APPIMAGE_PAYLOAD}/styles/breeze-dark.qss" "${APPIMAGE_PAYLOAD}/styles/breeze-light.qss"; do
        require_file "$path"
    done
    for size in 16 22 24 32 48 64 128 256 512; do
        require_file "${ASSET_DIR}/hicolor/${size}x${size}/apps/portapad.png"
    done

    python3 - "$COMPONENT_MANIFEST" "$APP_ID" "$APP_NAME" "$APP_VERSION" "$DESKTOP_ID" <<'PYMANIFEST'
import json
from pathlib import Path
import sys
path = Path(sys.argv[1])
expected_id, expected_name, expected_version, expected_desktop = sys.argv[2:]
try:
    data = json.loads(path.read_text(encoding="utf-8"))
except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
    raise SystemExit(f"Invalid Suite Pythoine component manifest: {exc}")
expected = {
    "id": expected_id,
    "name": expected_name,
    "version": expected_version,
    "component_kind": "reader",
    "desktop_id": expected_desktop,
    "publisher_id": "brunonlinespace",
}
for key, value in expected.items():
    if data.get(key) != value:
        raise SystemExit(f"Suite component manifest mismatch for {key}: {data.get(key)!r} != {value!r}")
if data.get("portable_command") != ["main.py"]:
    raise SystemExit("Suite component manifest must declare portable_command [\"main.py\"]")
if data.get("extensions") != [".pdf"]:
    raise SystemExit("Suite component manifest must declare only the .pdf extension")
if data.get("tagline") != "Friendly. Fast. Focused.":
    raise SystemExit("Suite component manifest has the wrong Pad-family tagline")
capabilities = data.get("capabilities")
if capabilities != {"routing": True, "open": True, "create": False}:
    raise SystemExit("Suite component manifest has unexpected capabilities")
PYMANIFEST

    grep -Fq "APP_NAME = \"${APP_NAME}\"" "$SOURCE_FILE" || die "Canonical source name mismatch."
    grep -Fq "APP_ID = \"${APP_ID}\"" "$SOURCE_FILE" || die "Canonical source ID mismatch."
    grep -Fq "APP_VERSION = \"${APP_VERSION}\"" "$SOURCE_FILE" || die "Canonical source version mismatch."
    grep -Fq 'GUI smoke test passed.' "$SOURCE_FILE" || die "Canonical source is missing the GUI smoke-test success marker."
    grep -Fq -- '--portapad-smoke-test' "$SOURCE_FILE" || die "Canonical source is missing --portapad-smoke-test."
}

run_release_qa() {
    log "Running Portapad release/static/security QA"
    # Call nested QA through Bash so ZIP/file-manager extraction does not need
    # to preserve the helper's executable bit.
    bash "$QA_RUNNER"
}

validate_desktop_entry_basic() {
    local desktop="$1"
    grep -Fqx '[Desktop Entry]' "$desktop" || die "Invalid desktop entry: $desktop"
    grep -Eq '^Type=Application$' "$desktop" || die "Desktop Entry requires Type=Application"
    grep -Eq '^Name=Portapad$' "$desktop" || die "Desktop Entry requires Name=Portapad"
    grep -Eq '^Exec=portapad([[:space:]]|$)' "$desktop" || die "Desktop Entry requires Exec=portapad"
    grep -Eq '^Icon=portapad$' "$desktop" || die "Desktop Entry requires Icon=portapad"
    grep -Eq '^MimeType=application/pdf;$' "$desktop" || die "Desktop Entry must advertise only application/pdf for Portapad"
}

validate_appstream_basic() {
    local metainfo="$1"
    python3 - "$metainfo" "$APP_VERSION" <<'PYXML'
from pathlib import Path
import sys
import xml.etree.ElementTree as ET
path=Path(sys.argv[1]); version=sys.argv[2]
root=ET.parse(path).getroot()
def txt(tag):
    node=root.find(tag)
    return (node.text or '').strip() if node is not None else ''
assert txt('id') == 'io.github.brunonlinespace.portapad'
assert txt('project_license') == 'GPL-3.0-or-later'
assert txt('name') == 'Portapad'
assert txt("launchable[@type='desktop-id']") == 'portapad.desktop'
actual={(node.text or '').strip() for node in root.findall('./provides/mediatype')}
assert actual == {'application/pdf'}, actual
assert any(node.attrib.get('version') == version for node in root.findall('./releases/release'))
PYXML
}

prepare_environment() {
    log "Preparing isolated build environment"
    rm -rf "$BUILD_ROOT"
    clean_source_python_caches
    mkdir -p "$BUILD_ROOT" "$DIST_DIR" "$CACHE_DIR"
    chmod 0700 "$CACHE_DIR"
    python3 -m venv "$VENV"
    "$VENV/bin/python" -m pip install --upgrade pip wheel setuptools
    "$VENV/bin/python" -m pip install -r "$RUNTIME_REQUIREMENTS" -r "$PDF_JOIN_REQUIREMENTS" -r "$BUILD_REQUIREMENTS"
    PYTHONPYCACHEPREFIX="${BUILD_ROOT}/pycache" \
        "$VENV/bin/python" -m compileall -q \
        -x '(^|/)(build|dist|\.git|\.venv|venv)(/|$)' \
        "$SOURCE_ENTRY" "$PROGRAM_ROOT"
    "$VENV/bin/python" -m pip check
    log "Verifying Qt PDF modules before PyInstaller"
    "$VENV/bin/python" - <<'PYPDFMODULES' || die "Qt PDF preflight failed. Portapad requires PyQt6 with QtPdf and QtPdfWidgets; verify the pinned pre-6.12 PyQt6 installation."
from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
from PyQt6.QtPdf import QPdfBookmarkModel, QPdfDocument
from PyQt6.QtPdfWidgets import QPdfView
print(f"Qt PDF imports passed (PyQt6 {PYQT_VERSION_STR}, Qt {QT_VERSION_STR}).")
PYPDFMODULES
    PYTHONPATH="$PROGRAM_ROOT" "$VENV/bin/python" "$PDF_JOIN_SOURCE" --self-test-pypdf
    "$VENV/bin/python" -m pip freeze --all > "$PYTHON_LOCK"
}

freeze_application() {
    log "Freezing Portapad with PyInstaller"
    "$VENV/bin/python" -m PyInstaller \
        --clean --noconfirm \
        --distpath "$PYI_DIST" \
        --workpath "$PYI_WORK" \
        "$PYINSTALLER_SPEC"
    [[ -x "${PYI_DIST}/portapad/portapad" ]] || die "PyInstaller executable was not created."
}

assemble_appdir() {
    log "Dynamically assembling AppDir"
    rm -rf "$APPDIR"
    mkdir -p \
        "$APPDIR/usr/bin" \
        "$APPDIR/usr/lib/portapad" \
        "$APPDIR/usr/share/applications" \
        "$APPDIR/usr/share/icons/hicolor/scalable/apps" \
        "$APPDIR/usr/share/metainfo" \
        "$APPDIR/usr/share/portapad/styles" \
        "$APPDIR/usr/share/doc/portapad"

    cp -a "${PYI_DIST}/portapad/." "$APPDIR/usr/lib/portapad/"
    ln -s ../lib/portapad/portapad "$APPDIR/usr/bin/portapad"
    install -m 0755 "${APPIMAGE_PAYLOAD}/AppRun" "$APPDIR/AppRun"
    install -m 0644 "${APPIMAGE_PAYLOAD}/portapad.desktop" "$APPDIR/portapad.desktop"
    install -m 0644 "${APPIMAGE_PAYLOAD}/portapad.desktop" "$APPDIR/usr/share/applications/portapad.desktop"
    install -m 0644 "${APPIMAGE_PAYLOAD}/portapad.png" "$APPDIR/portapad.png"
    install -m 0644 "${APPIMAGE_PAYLOAD}/portapad.svg" "$APPDIR/portapad.svg"
    install -m 0644 "${APPIMAGE_PAYLOAD}/portapad.svg" "$APPDIR/usr/share/icons/hicolor/scalable/apps/portapad.svg"
    for size in 16 22 24 32 48 64 128 256 512; do
        target="$APPDIR/usr/share/icons/hicolor/${size}x${size}/apps"
        mkdir -p "$target"
        install -m 0644 "${ASSET_DIR}/hicolor/${size}x${size}/apps/portapad.png" "$target/portapad.png"
    done
    # Runtime-only source-generated link: never ship .DirIcon in the portable ZIP.
    ln -s portapad.png "$APPDIR/.DirIcon"

    install -m 0644 "${APPIMAGE_PAYLOAD}/io.github.brunonlinespace.portapad.metainfo.xml" \
        "$APPDIR/usr/share/metainfo/io.github.brunonlinespace.portapad.metainfo.xml"
    install -m 0644 "${APPIMAGE_PAYLOAD}/styles/breeze-dark.qss" "$APPDIR/usr/share/portapad/styles/breeze-dark.qss"
    install -m 0644 "${APPIMAGE_PAYLOAD}/styles/breeze-light.qss" "$APPDIR/usr/share/portapad/styles/breeze-light.qss"
    install -m 0644 "${PROGRAM_ROOT}/LICENSE" "$APPDIR/usr/share/doc/portapad/LICENSE"
    install -m 0644 "${PROGRAM_ROOT}/README.md" "$APPDIR/usr/share/doc/portapad/README.md"
    install -m 0644 "${DOCS_DIR}/CHANGELOG.md" "$APPDIR/usr/share/doc/portapad/CHANGELOG.md"

    validate_desktop_entry_basic "$APPDIR/portapad.desktop"
    validate_desktop_entry_basic "$APPDIR/usr/share/applications/portapad.desktop"
    validate_appstream_basic "$APPDIR/usr/share/metainfo/io.github.brunonlinespace.portapad.metainfo.xml"
    if command -v desktop-file-validate >/dev/null 2>&1; then
        desktop-file-validate "$APPDIR/portapad.desktop"
        desktop-file-validate "$APPDIR/usr/share/applications/portapad.desktop"
    else
        printf 'Info: desktop-file-validate unavailable; built-in checks passed.\n' >&2
    fi
    if command -v appstreamcli >/dev/null 2>&1; then
        appstreamcli validate --no-net "$APPDIR/usr/share/metainfo/io.github.brunonlinespace.portapad.metainfo.xml"
    else
        printf 'Info: appstreamcli unavailable; built-in AppStream checks passed.\n' >&2
    fi
}

prepare_smoke_home() {
    rm -rf "$SMOKE_HOME"
    mkdir -p "$SMOKE_HOME/.config" "$SMOKE_HOME/.cache" "$SMOKE_HOME/.local/share" "$SMOKE_HOME/Documents"
}

run_gui_smoke_test() {
    local label="$1"; shift
    local smoke_log status
    prepare_smoke_home
    smoke_log="$(mktemp "${TMPDIR:-/tmp}/portapad-gui-smoke.XXXXXX.log")"
    log "Running ${label} off-screen GUI smoke test"
    set +e
    timeout 30s env \
        HOME="$SMOKE_HOME" \
        XDG_CONFIG_HOME="$SMOKE_HOME/.config" \
        XDG_CACHE_HOME="$SMOKE_HOME/.cache" \
        XDG_DATA_HOME="$SMOKE_HOME/.local/share" \
        QT_QPA_PLATFORM=offscreen \
        QT_QUICK_BACKEND=software \
        "$@" --portapad-smoke-test >"$smoke_log" 2>&1
    status=$?
    set -e
    if [[ "$status" -ne 0 ]] || ! grep -Fq 'GUI smoke test passed.' "$smoke_log"; then
        cat "$smoke_log" >&2
        rm -f "$smoke_log"
        die "${label} GUI smoke test failed with exit code ${status}."
    fi
    rm -f "$smoke_log"
}

run_version_smoke_test() {
    local label="$1"; shift
    local smoke_log expected status
    expected="${APP_NAME} ${APP_VERSION}"
    prepare_smoke_home
    smoke_log="$(mktemp "${TMPDIR:-/tmp}/portapad-version.XXXXXX.log")"
    log "Running ${label} version smoke test"
    set +e
    timeout 30s env \
        HOME="$SMOKE_HOME" \
        XDG_CONFIG_HOME="$SMOKE_HOME/.config" \
        XDG_CACHE_HOME="$SMOKE_HOME/.cache" \
        XDG_DATA_HOME="$SMOKE_HOME/.local/share" \
        QT_QPA_PLATFORM=offscreen \
        QT_QUICK_BACKEND=software \
        "$@" --version >"$smoke_log" 2>&1
    status=$?
    set -e
    if [[ "$status" -ne 0 ]] || ! grep -Fxq "$expected" "$smoke_log"; then
        cat "$smoke_log" >&2
        rm -f "$smoke_log"
        die "${label} version smoke test failed with exit code ${status}."
    fi
    rm -f "$smoke_log"
}

run_theme_smoke_matrix() {
    local label="$1"; shift
    run_gui_smoke_test "${label} system-theme" "$@" --appimage-theme=system
    run_gui_smoke_test "${label} dark-theme" "$@" --appimage-theme=dark
    run_gui_smoke_test "${label} light-theme" "$@" --appimage-theme=light
    run_version_smoke_test "${label} system-theme" "$@" --appimage-theme=system
    run_version_smoke_test "${label} dark-theme" "$@" --appimage-theme=dark
    run_version_smoke_test "${label} light-theme" "$@" --appimage-theme=light
}

run_pdf_join_smoke_test() {
    local label="$1"; shift
    local output status
    log "Running ${label} bundled-pypdf PDF join self-test"
    set +e
    output="$(timeout 30s env QT_QPA_PLATFORM=offscreen "$@" --portapad-pdf-join-self-test 2>&1)"
    status=$?
    set -e
    if [[ "$status" -ne 0 ]] || [[ "$output" != PDF\ join\ self-test\ passed* ]]; then
        printf '%s\n' "$output" >&2
        die "${label} PDF join self-test failed."
    fi
}

validate_bundle() {
    log "Validating Qt bundle"
    find "$APPDIR/usr/lib/portapad" -name 'libqxcb.so' -print -quit | grep -q . \
        || die "Qt XCB platform plugin was not bundled."
    find "$APPDIR/usr/lib/portapad" \( -name 'libqwayland*.so' -o -name '*wayland*.so' \) -print -quit | grep -q . \
        || printf 'Warning: Qt Wayland plugin was not detected; test native Wayland display/input integration carefully.\n' >&2
    find "$APPDIR/usr/lib/portapad" \( -iname '*Qt6Pdf*' -o -iname '*QtPdf*' \) -print -quit | grep -q . \
        || die "Qt PDF libraries were not bundled."
    find "$APPDIR/usr/lib/portapad" \( -iname '*Qt6PrintSupport*' -o -iname '*QtPrintSupport*' \) -print -quit | grep -q . \
        || die "Qt Print Support was not bundled."
    if find "$APPDIR/usr/lib/portapad" -iname '*WebEngine*' -print -quit | grep -q .; then
        die "Qt WebEngine was bundled unexpectedly; Portapad does not require it."
    fi
    run_theme_smoke_matrix "AppDir" "$APPDIR/AppRun"
    run_pdf_join_smoke_test "AppDir" "$APPDIR/AppRun"
}

elf_sanity_check() {
    local tool="$1" magic size
    require_file "$tool"
    size="$(stat -c %s "$tool")"
    [[ "$size" -gt 0 && "$size" -le "$MAX_TOOL_BYTES" ]] \
        || die "appimagetool invalid size: ${size} bytes."
    magic="$(od -An -tx1 -N4 "$tool" | tr -d ' \n')"
    [[ "$magic" == "7f454c46" ]] || die "appimagetool is not an ELF executable: $tool"
}

download_tool() {
    local url="$1"
    local destination="$2"
    local part="${destination}.part"
    [[ "$url" == https://* ]] || die "appimagetool URL must use HTTPS."
    rm -f "$part"
    if command -v curl >/dev/null 2>&1; then
        curl --proto '=https' --tlsv1.2 --fail --location --retry 3 --retry-all-errors \
            --connect-timeout 30 --max-time 300 --max-filesize "$MAX_TOOL_BYTES" \
            --output "$part" "$url"
    else
        wget --https-only --tries=3 --timeout=30 --output-document="$part" "$url"
    fi
    [[ -f "$part" ]] || die "appimagetool download produced no file."
    elf_sanity_check "$part"
    chmod 0755 "$part"
    mv -f "$part" "$destination"
}

prepare_appimagetool() {
    local tool url
    mkdir -p "$CACHE_DIR"
    chmod 0700 "$CACHE_DIR"
    if [[ -n "${APPIMAGETOOL_PATH:-}" ]]; then
        tool="$(readlink -f -- "$APPIMAGETOOL_PATH")"
        [[ -x "$tool" ]] || die "APPIMAGETOOL_PATH is not executable: $tool"
        log "Using appimagetool supplied through APPIMAGETOOL_PATH"
    else
        tool="${CACHE_DIR}/appimagetool-${ARCH}.AppImage"
        url="${APPIMAGETOOL_URL:-https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-${ARCH}.AppImage}"
        if [[ ! -x "$tool" ]]; then
            log "Downloading official appimagetool"
            download_tool "$url" "$tool"
        else
            log "Using cached appimagetool"
        fi
    fi
    elf_sanity_check "$tool"
    if [[ -n "${APPIMAGETOOL_SHA256:-}" ]]; then
        [[ "$APPIMAGETOOL_SHA256" =~ ^[[:xdigit:]]{64}$ ]] \
            || die "APPIMAGETOOL_SHA256 must be 64 hexadecimal characters."
        printf '%s  %s\n' "$APPIMAGETOOL_SHA256" "$tool" | sha256sum --check --status \
            || die "appimagetool SHA-256 verification failed."
    elif [[ "${PORTAPAD_RELEASE_BUILD:-0}" == "1" ]]; then
        die "PORTAPAD_RELEASE_BUILD=1 requires APPIMAGETOOL_SHA256."
    else
        printf 'Warning: APPIMAGETOOL_SHA256 not supplied; resolved hash will be recorded.\n' >&2
    fi
    APPIMAGETOOL_RESOLVED="$tool"
}

build_appimage() {
    prepare_appimagetool
    log "Creating ${APPIMAGE##*/}"
    rm -f "$APPIMAGE" "$SHA_FILE"
    ARCH="$ARCH" VERSION="$APP_VERSION" \
        "$APPIMAGETOOL_RESOLVED" --appimage-extract-and-run "$APPDIR" "$APPIMAGE"
    [[ -s "$APPIMAGE" ]] || die "appimagetool did not create expected output."
    chmod 0755 "$APPIMAGE"
    run_theme_smoke_matrix "final AppImage" "$APPIMAGE" --appimage-extract-and-run
    run_pdf_join_smoke_test "final AppImage" "$APPIMAGE" --appimage-extract-and-run
    (cd "$DIST_DIR" && sha256sum "${APPIMAGE##*/}" > "${SHA_FILE##*/}")
}

write_build_info() {
    {
        echo "Portapad AppImage build"
        echo "Version: ${APP_VERSION}"
        echo "Architecture: ${ARCH}"
        echo "Release mode: ${PORTAPAD_RELEASE_BUILD:-0}"
        echo "Built: $(date --iso-8601=seconds)"
        echo "Host: ${HOST_NAME}"
        echo "Fedora release: ${FEDORA_RELEASE}"
        echo "Privilege policy: non-privileged; no sudo/dnf/su/pkexec"
        echo "System Python: $(python3 --version 2>&1)"
        echo "Build Python: $("$VENV/bin/python" --version 2>&1)"
        echo "PyInstaller: $("$VENV/bin/python" -m PyInstaller --version)"
        "$VENV/bin/python" - <<'PYVERS'
from PyQt6.QtCore import PYQT_VERSION_STR, QT_VERSION_STR
print(f"PyQt6: {PYQT_VERSION_STR}")
print(f"Qt: {QT_VERSION_STR}")
PYVERS
        echo "main.py SHA-256: $(sha256sum "$SOURCE_ENTRY" | awk '{print $1}')"
        echo "Public root README.md SHA-256: $(sha256sum "$PUBLIC_README" | awk '{print $1}')"
        echo "Suite component manifest SHA-256: $(sha256sum "$COMPONENT_MANIFEST" | awk '{print $1}')"
        echo "portapad.py SHA-256: $(sha256sum "$SOURCE_FILE" | awk '{print $1}')"
        echo "SOURCE_MANIFEST.sha256 SHA-256: $(sha256sum "$SOURCE_MANIFEST" | awk '{print $1}')"
        echo "Runtime requirements SHA-256: $(sha256sum "$RUNTIME_REQUIREMENTS" | awk '{print $1}')"
        echo "PDF join requirements SHA-256: $(sha256sum "$PDF_JOIN_REQUIREMENTS" | awk '{print $1}')"
        echo "pdf_join.py SHA-256: $(sha256sum "$PDF_JOIN_SOURCE" | awk '{print $1}')"
        echo "Build requirements SHA-256: $(sha256sum "$BUILD_REQUIREMENTS" | awk '{print $1}')"
        echo "PyInstaller spec SHA-256: $(sha256sum "$PYINSTALLER_SPEC" | awk '{print $1}')"
        echo "Builder SHA-256: $(sha256sum "$0" | awk '{print $1}')"
        echo "appimagetool: ${APPIMAGETOOL_RESOLVED}"
        echo "appimagetool SHA-256: $(sha256sum "$APPIMAGETOOL_RESOLVED" | awk '{print $1}')"
        echo "Output: ${APPIMAGE##*/}"
        echo "Output SHA-256: $(sha256sum "$APPIMAGE" | awk '{print $1}')"
        echo "Desktop routing: PDF only (application/pdf)"
        echo "Qt bundle checks: XCB required; Qt PDF required; Qt PrintSupport required; WebEngine rejected"
        echo "Smoke tests: AppDir GUI + version PASS (system/dark/light) + PDF join PASS; final AppImage GUI + version PASS (system/dark/light) + PDF join PASS"
        echo "Source cleanliness: __pycache__/pyc/pyo removed before QA/build and at exit"
    } > "$BUILD_INFO"
}

main() {
    check_non_privileged_policy
    check_host_prerequisites
    check_inputs
    clean_source_python_caches
    run_release_qa
    clean_source_python_caches
    prepare_environment
    freeze_application
    assemble_appdir
    validate_bundle
    build_appimage
    write_build_info
    clean_source_python_caches
    log "Build complete"
    printf 'AppImage: %s\nChecksum: %s\nBuild information: %s\nPython lock: %s\n' \
        "$APPIMAGE" "$SHA_FILE" "$BUILD_INFO" "$PYTHON_LOCK"
}

main "$@"
