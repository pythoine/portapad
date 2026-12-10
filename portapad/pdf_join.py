#!/usr/bin/env python3
"""Optional hybrid PDF joining backend for Portapad.

Portable source prefers optional pypdf when a supported version is installed and
falls back to host pdfunite otherwise. Frozen AppImage/Windows builds deliberately
use bundled pypdf for reproducible self-contained behaviour. Nothing here imports
pypdf unless PDF joining is used or packaging QA explicitly invokes the self-test.
"""
from __future__ import annotations

import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MAX_MERGE_FILES = 64
# A joined PDF must stay inside the same limits as a PDF Portapad can open.
MAX_MERGE_PAGES = 10_000
MAX_FILE_SIZE = 512 * 1024 * 1024
MAX_MERGE_TOTAL_BYTES = MAX_FILE_SIZE
MAX_JOIN_OUTPUT_BYTES = MAX_FILE_SIZE
MIN_PYPDF_VERSION = (6, 10, 0)
MAX_PYPDF_VERSION = (7, 0, 0)
MAX_BACKEND_DIAGNOSTIC_CHARS = 16_384


class PdfJoinError(RuntimeError):
    pass


class PdfJoinCancelled(PdfJoinError):
    pass


class PdfJoinInstallError(PdfJoinError):
    """Installation failed; the already verified temporary PDF may be recovered."""
    pass


def _normal(path: str) -> str:
    return os.path.normcase(os.path.abspath(os.path.expanduser(os.fspath(path))))


def inspect_file(path: str, *, max_file_size: int = MAX_FILE_SIZE) -> dict:
    path = os.path.abspath(os.path.expanduser(os.fspath(path)))
    try:
        info = os.stat(path)
    except OSError as exc:
        raise PdfJoinError(f"Could not inspect PDF: {exc}") from exc
    if not stat.S_ISREG(info.st_mode):
        raise PdfJoinError("The selected path is not a regular file.")
    if info.st_size > max_file_size:
        raise PdfJoinError(f"The PDF exceeds the {max_file_size // (1024 * 1024)} MiB safety limit.")
    with open(path, "rb") as handle:
        if handle.read(5) != b"%PDF-":
            raise PdfJoinError("The file does not begin with a valid PDF signature.")
    return {"path": path, "bytes": int(info.st_size)}


def _parsed_version(value: str) -> tuple[int, int, int] | None:
    match = re.match(r"^\s*(\d+)\.(\d+)(?:\.(\d+))?", str(value or ""))
    if not match:
        return None
    return tuple(int(part or 0) for part in match.groups(default="0"))


def pypdf_status() -> dict:
    """Probe pypdf lazily and enforce Portapad's declared supported range."""
    try:
        import pypdf
    except Exception as exc:
        return {"available": False, "supported": False, "version": None, "reason": str(exc)}

    version = str(getattr(pypdf, "__version__", "")).strip() or "unknown"
    parsed = _parsed_version(version)
    supported = bool(parsed and MIN_PYPDF_VERSION <= parsed < MAX_PYPDF_VERSION)
    reason = None
    if not supported:
        reason = (
            f"installed pypdf {version} is outside PortaPad's supported range "
            f">=6.10,<7"
        )
    return {"available": True, "supported": supported, "version": version, "reason": reason}


def pypdf_available() -> bool:
    return bool(pypdf_status()["supported"])


def resolve_backend(*, frozen: bool | None = None) -> dict | None:
    """Resolve the backend according to Portapad's distribution policy."""
    if frozen is None:
        frozen = bool(getattr(sys, "frozen", False))

    status = pypdf_status()
    if frozen:
        if status["supported"]:
            return {
                "kind": "pypdf",
                "label": f"bundled pypdf {status['version']}",
                "path": None,
                "preferred": True,
                "note": None,
            }
        return None

    if status["supported"]:
        return {
            "kind": "pypdf",
            "label": f"preferred optional pypdf {status['version']}",
            "path": None,
            "preferred": True,
            "note": None,
        }

    pdfunite = shutil.which("pdfunite")
    if pdfunite:
        pypdf_note = "Optional pypdf is not installed"
        if status["available"] and status["reason"]:
            pypdf_note = status["reason"].capitalize()
        return {
            "kind": "pdfunite",
            "label": "system pdfunite fallback",
            "path": os.path.abspath(pdfunite),
            "preferred": False,
            "note": (
                f"{pypdf_note}, so PortaPad is using the system pdfunite fallback. "
                "This keeps portable PortaPad dependency-light, but large or complex "
                "joins may take longer and output compatibility can differ. Install a "
                "supported pypdf version (>=6.10,<7) in this Python environment to use "
                "the preferred joining backend."
            ),
        }
    return None


def backend_help_text() -> str:
    status = pypdf_status()
    if bool(getattr(sys, "frozen", False)):
        detail = f" ({status['reason']})" if status.get("reason") else ""
        return (
            "This packaged PortaPad build could not load a supported bundled pypdf "
            f"PDF-joining backend{detail}. Reinstall or rebuild the package; the normal "
            "reader remains usable."
        )
    pypdf_detail = "pypdf is not installed"
    if status["available"] and status.get("reason"):
        pypdf_detail = status["reason"]
    return (
        f"PortaPad cannot use its preferred PDF-joining backend because {pypdf_detail}, "
        "and the host 'pdfunite' fallback was not found.\n\n"
        "For portable source, install a supported pypdf version in the Python "
        "environment used to run PortaPad:\n\n"
        "    python3 -m pip install 'pypdf>=6.10,<7'\n\n"
        "Alternatively, install pdfunite with your operating system package manager "
        "and PortaPad will use it as a dependency-free fallback. If you do not use PDF "
        "joining, no extra dependency is required. You can hide the feature for a "
        "launch with --disable-pdf-join."
    )


def _temp_output(destination: str) -> tuple[int, str]:
    """Create an exclusive destination-side temp using normal 0666+umask semantics."""
    destination = os.path.abspath(os.path.expanduser(os.fspath(destination)))
    directory = os.path.dirname(destination) or "."
    os.makedirs(directory, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    for _ in range(128):
        candidate = os.path.join(
            directory, f".portapad-join-{secrets.token_hex(12)}.tmp.pdf"
        )
        try:
            return os.open(candidate, flags, 0o666), candidate
        except FileExistsError:
            continue
    raise PdfJoinError("Could not create a unique temporary output file.")


def _windows_join_sharing_error(exc: OSError) -> bool:
    """Only Windows sharing (32) and lock (33) violations are retryable."""
    return os.name == "nt" and getattr(exc, "winerror", None) in (32, 33)


def install_joined_output(temporary: str, destination: str) -> None:
    """Atomically install a verified join, preserving an existing target's mode.

    Linux retains one immediate os.replace(); only transient Windows file-sharing
    errors receive three bounded retries. Never delete/overwrite by non-atomic
    fallback. Callers retain a verified temporary PDF if installation fails.
    """
    temporary = os.path.abspath(os.path.expanduser(os.fspath(temporary)))
    destination = os.path.abspath(os.path.expanduser(os.fspath(destination)))
    try:
        existing_mode = stat.S_IMODE(os.stat(destination).st_mode)
    except FileNotFoundError:
        existing_mode = None
    except OSError as exc:
        raise PdfJoinInstallError(f"Could not inspect the destination PDF: {exc}") from exc

    if existing_mode is not None:
        try:
            os.chmod(temporary, existing_mode)
        except OSError as exc:
            raise PdfJoinInstallError(
                f"Could not preserve the destination permissions: {exc}"
            ) from exc

    # Delay is confined to the Windows rename operation; Linux makes exactly
    # the same single atomic replacement attempt as in Portapad 1.2.0.
    windows_retry_delays = (0.10, 0.20, 0.30)
    for attempt in range(len(windows_retry_delays) + 1):
        try:
            os.replace(temporary, destination)
            return
        except OSError as exc:
            if _windows_join_sharing_error(exc):
                if attempt < len(windows_retry_delays):
                    time.sleep(windows_retry_delays[attempt])
                    continue
                raise PdfJoinInstallError(
                    "Windows could not install the joined PDF after retrying a "
                    "sharing/lock violation. Close applications using the target "
                    f"or temporary PDF and try again. Details: {exc}"
                ) from exc
            raise PdfJoinInstallError(f"Could not install the joined PDF: {exc}") from exc


def _reader_has_page_annotations(reader) -> bool:
    try:
        return any("/Annots" in page for page in reader.pages)
    except Exception:
        return False


def _append_reader(writer, reader, *, strip_annotations: bool = False) -> None:
    """Append a reader, optionally suppressing page annotations during cloning."""
    if not strip_annotations:
        writer.append(reader, import_outline=False)
        return

    from pypdf.generic import NameObject

    removed = []
    try:
        for page in reader.pages:
            had_annots = "/Annots" in page
            annots = page.pop("/Annots", None) if had_annots else None
            removed.append((page, had_annots, annots))
        writer.append(reader, import_outline=False)
    finally:
        for page, had_annots, annots in removed:
            if had_annots:
                page[NameObject("/Annots")] = annots


def _join_with_pypdf(paths, temporary, *, progress=None, cancelled=None) -> dict:
    status = pypdf_status()
    if not status["supported"]:
        raise PdfJoinError(status.get("reason") or "A supported pypdf version could not be loaded.")
    try:
        from pypdf import PdfReader, PdfWriter, __version__ as version
    except Exception as exc:
        raise PdfJoinError(f"pypdf could not be loaded: {exc}") from exc

    # Compatibility mode is intentionally narrow in trigger but broad in effect:
    # if malformed annotation data makes pypdf fail, that source is retried without
    # /Annots. The UI explicitly warns that links/comments/widgets may be omitted.
    strip_annotations_for: set[str] = set()

    while True:
        writer = PdfWriter()
        total_pages = 0
        retry_path = None
        try:
            for index, path in enumerate(paths, start=1):
                if cancelled and cancelled():
                    raise PdfJoinCancelled("PDF joining was cancelled.")
                if progress:
                    progress(index - 1, len(paths), path)
                try:
                    reader = PdfReader(path, strict=False)
                    if reader.is_encrypted:
                        raise PdfJoinError(f"{Path(path).name} is encrypted/password-protected.")
                    page_count = len(reader.pages)
                    if page_count < 1:
                        raise PdfJoinError(f"{Path(path).name} contains no pages.")
                    total_pages += page_count
                    if total_pages > MAX_MERGE_PAGES:
                        raise PdfJoinError(
                            f"The selected set exceeds the {MAX_MERGE_PAGES:,}-page merge safety limit."
                        )
                    try:
                        _append_reader(
                            writer,
                            reader,
                            strip_annotations=path in strip_annotations_for,
                        )
                    except Exception:
                        if path not in strip_annotations_for and _reader_has_page_annotations(reader):
                            retry_path = path
                            break
                        raise
                except PdfJoinError:
                    raise
                except Exception as exc:
                    raise PdfJoinError(f"Could not read {Path(path).name}: {exc}") from exc

            if retry_path is not None:
                strip_annotations_for.add(retry_path)
                continue

            if progress:
                progress(len(paths), len(paths), None)
            with open(temporary, "wb") as handle:
                writer.write(handle)
                handle.flush()
                os.fsync(handle.fileno())
            return {
                "backend": "pypdf",
                "backend_label": f"pypdf {version}",
                "pages": total_pages,
                "annotations_skipped": sorted(strip_annotations_for),
            }
        finally:
            try:
                writer.close()
            except Exception:
                pass


def _bounded_diagnostics(handle) -> str:
    try:
        handle.flush()
        handle.seek(0, os.SEEK_END)
        size = handle.tell()
        # Read only the tail shown to the user; diagnostics can otherwise be huge.
        start = max(0, size - (MAX_BACKEND_DIAGNOSTIC_CHARS * 4))
        handle.seek(start)
        data = handle.read()
    except Exception:
        return ""
    if isinstance(data, bytes):
        text = data.decode("utf-8", errors="replace")
    else:
        text = str(data)
    text = text.strip()
    return text[-MAX_BACKEND_DIAGNOSTIC_CHARS:]


def _join_with_pdfunite(executable, paths, temporary, *, progress=None, cancelled=None) -> dict:
    """Run pdfunite without pipe back-pressure and reap it on every exit path."""
    if progress:
        progress(0, len(paths), None)
    command = [executable, *paths, temporary]
    with tempfile.TemporaryFile(mode="w+b") as diagnostics:
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=diagnostics,
                shell=False,
                close_fds=(sys.platform != "win32"),
            )
        except OSError as exc:
            raise PdfJoinError(f"Could not start pdfunite: {exc}") from exc

        try:
            while True:
                returncode = process.poll()
                if returncode is not None:
                    break
                if cancelled and cancelled():
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    raise PdfJoinCancelled("PDF joining was cancelled.")
                time.sleep(0.05)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()

        if process.returncode != 0:
            detail = _bounded_diagnostics(diagnostics) or "pdfunite returned an error."
            raise PdfJoinError(f"pdfunite failed (exit {process.returncode}):\n{detail}")

    if progress:
        progress(len(paths), len(paths), None)
    return {"backend": "pdfunite", "backend_label": "pdfunite", "pages": None}


def create_joined_temp(paths, destination, backend, *, progress=None, cancelled=None) -> dict:
    paths = [os.path.abspath(os.path.expanduser(os.fspath(p))) for p in paths]
    if len(paths) < 2:
        raise PdfJoinError("Select at least two PDFs to join.")
    if len(paths) > MAX_MERGE_FILES:
        raise PdfJoinError(f"Only {MAX_MERGE_FILES} PDFs can be joined in one operation.")
    destination = os.path.abspath(os.path.expanduser(os.fspath(destination)))
    if any(_normal(path) == _normal(destination) for path in paths):
        raise PdfJoinError("The joined output cannot replace one of its source PDFs.")
    records = [inspect_file(path) for path in paths]
    total_bytes = sum(record["bytes"] for record in records)
    if total_bytes > MAX_MERGE_TOTAL_BYTES:
        raise PdfJoinError(
            f"The selected set exceeds the {MAX_MERGE_TOTAL_BYTES // (1024 * 1024)} MiB aggregate merge safety limit."
        )

    descriptor, temporary = _temp_output(destination)
    os.close(descriptor)
    try:
        if backend["kind"] == "pypdf":
            result = _join_with_pypdf(paths, temporary, progress=progress, cancelled=cancelled)
        elif backend["kind"] == "pdfunite":
            result = _join_with_pdfunite(
                backend["path"], paths, temporary, progress=progress, cancelled=cancelled
            )
        else:
            raise PdfJoinError("Unknown PDF joining backend.")

        if not os.path.isfile(temporary) or os.path.getsize(temporary) <= 0:
            raise PdfJoinError("The PDF joining backend produced an empty output file.")
        output_bytes = os.path.getsize(temporary)
        if output_bytes > MAX_JOIN_OUTPUT_BYTES:
            raise PdfJoinError(
                f"The joined PDF is larger than PortaPad's {MAX_JOIN_OUTPUT_BYTES // (1024 * 1024)} MiB reader limit."
            )
        with open(temporary, "rb") as handle:
            if handle.read(5) != b"%PDF-":
                raise PdfJoinError("The PDF joining backend did not produce a valid PDF signature.")
        result.update({
            "files": len(paths),
            "bytes": total_bytes,
            "output_bytes": output_bytes,
            "temporary": temporary,
            "destination": destination,
        })
        temporary = None
        return result
    finally:
        if temporary:
            try:
                os.remove(temporary)
            except OSError:
                pass


def self_test_pypdf() -> dict:
    """Functional packaged-build QA. Deliberately requires supported pypdf."""
    status = pypdf_status()
    if not status["supported"]:
        raise PdfJoinError(status.get("reason") or "Supported pypdf is unavailable.")

    from pypdf import PdfReader, PdfWriter, __version__ as version
    from pypdf.generic import ArrayObject, DictionaryObject, FloatObject, NameObject

    with tempfile.TemporaryDirectory(prefix="portapad-pdf-join-selftest-") as tmp:
        base = Path(tmp)
        paths = []
        for name, pages in (("one.pdf", 2), ("two.pdf", 3)):
            path = base / name
            writer = PdfWriter()
            try:
                for _ in range(pages):
                    writer.add_blank_page(width=300, height=400)
                writer.write(str(path))
            finally:
                writer.close()
            paths.append(str(path))

        destination = str(base / "joined.pdf")
        backend = {"kind": "pypdf", "label": "self-test pypdf", "path": None}
        result = create_joined_temp(paths, destination, backend)
        temporary = result["temporary"]
        try:
            pages = len(PdfReader(temporary, strict=False).pages)
            if pages != 5:
                raise PdfJoinError(f"pypdf self-test expected 5 pages, got {pages}.")
        finally:
            try:
                os.remove(temporary)
            except OSError:
                pass

        malformed = base / "malformed-annotation.pdf"
        writer = PdfWriter()
        try:
            page = writer.add_blank_page(width=300, height=400)
            action = DictionaryObject({NameObject("/S"): NameObject("/GoTo")})
            annotation = DictionaryObject({
                NameObject("/Type"): NameObject("/Annot"),
                NameObject("/Subtype"): NameObject("/Link"),
                NameObject("/Rect"): ArrayObject([
                    FloatObject(10), FloatObject(10), FloatObject(80), FloatObject(30)
                ]),
                NameObject("/A"): writer._add_object(action),
            })
            page[NameObject("/Annots")] = ArrayObject([writer._add_object(annotation)])
            writer.write(str(malformed))
        finally:
            writer.close()

        reader = PdfReader(str(malformed), strict=False)
        compatibility_writer = PdfWriter()
        compatibility = base / "compatibility.pdf"
        try:
            _append_reader(compatibility_writer, reader, strip_annotations=True)
            compatibility_writer.write(str(compatibility))
        finally:
            compatibility_writer.close()
        compatibility_pages = len(PdfReader(str(compatibility), strict=False).pages)
        if compatibility_pages != 1:
            raise PdfJoinError(
                f"pypdf annotation compatibility self-test expected 1 page, got {compatibility_pages}."
            )

        return {"pypdf": version, "pages": pages, "compatibility_pages": compatibility_pages}


if __name__ == "__main__":
    if "--self-test-pypdf" in sys.argv[1:]:
        result = self_test_pypdf()
        print(
            f"PDF join self-test passed with pypdf {result['pypdf']} "
            f"({result['pages']} pages; annotation compatibility PASS)."
        )
        raise SystemExit(0)
    print(resolve_backend())
