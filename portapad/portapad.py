#!/usr/bin/env python3
# ==============================================================================
# Portapad - a lightweight cross-platform PDF reader written with PyQt6
# Copyright (C) 2026 Bruno Machado
#
# GPLv3-or-later
#
# Version: 1.2.8
# Source revision: 1.2.8
# ==============================================================================

import html
import json
import math
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import traceback
import unicodedata
from pathlib import Path
from datetime import datetime

from PyQt6 import sip
from PyQt6.QtCore import (
    QEvent, QEventLoop, QMargins, QPointF, QRectF, QSize, Qt, QThread, QTimer, QUrl, pyqtSignal,
)
from PyQt6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QDesktopServices,
    QIcon,
    QKeySequence,
    QShortcut,
    QPainter,
    QPixmap,
    QPalette,
)
from PyQt6.QtPrintSupport import QPrintDialog, QPrinter
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QAbstractSpinBox,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPushButton,
    QProgressDialog,
    QSplitter,
    QSizePolicy,
    QSpinBox,
    QStyle,
    QStyleOptionComboBox,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QStyleFactory,
    QToolButton,
    QTreeView,
    QVBoxLayout,
    QWidget,
    QInputDialog,
)

try:
    from PyQt6.QtPdf import QPdfBookmarkModel, QPdfDocument
    from PyQt6.QtPdfWidgets import QPdfView
    PDF_MODULE_AVAILABLE = True
    PDF_IMPORT_ERROR = None
    PDF_NO_ERROR = getattr(QPdfDocument.Error, "None_", getattr(QPdfDocument.Error, "None", None))
except ImportError as exc:  # Graceful startup failure for incomplete Qt installs.
    QPdfBookmarkModel = None
    QPdfDocument = None
    QPdfView = QWidget
    PDF_MODULE_AVAILABLE = False
    PDF_IMPORT_ERROR = exc
    PDF_NO_ERROR = None

try:
    if __package__:
        from .pdf_join import (
            MAX_MERGE_FILES,
            MAX_MERGE_PAGES,
            MAX_MERGE_TOTAL_BYTES,
            PdfJoinCancelled,
            PdfJoinError,
            PdfJoinInstallError,
            backend_help_text,
            create_joined_temp,
            inspect_file as inspect_join_file,
            install_joined_output,
            resolve_backend as resolve_pdf_join_backend,
            self_test_pypdf as pdf_join_self_test_pypdf,
        )
    else:  # Preserve supported direct ``python portapad/portapad.py`` execution.
        from pdf_join import (
            MAX_MERGE_FILES,
            MAX_MERGE_PAGES,
            MAX_MERGE_TOTAL_BYTES,
            PdfJoinCancelled,
            PdfJoinError,
            PdfJoinInstallError,
            backend_help_text,
            create_joined_temp,
            inspect_file as inspect_join_file,
            install_joined_output,
            resolve_backend as resolve_pdf_join_backend,
            self_test_pypdf as pdf_join_self_test_pypdf,
        )
    PDF_JOIN_MODULE_AVAILABLE = True
    PDF_JOIN_IMPORT_ERROR = None
except Exception as exc:
    MAX_MERGE_FILES = 64
    MAX_MERGE_PAGES = 10_000
    MAX_MERGE_TOTAL_BYTES = 512 * 1024 * 1024
    PdfJoinCancelled = RuntimeError
    PdfJoinError = RuntimeError
    PdfJoinInstallError = RuntimeError
    _pdf_join_import_error_text = str(exc)
    backend_help_text = lambda error_text=_pdf_join_import_error_text: (
        f"PDF joining backend could not load: {error_text}"
    )
    create_joined_temp = None
    inspect_join_file = None
    install_joined_output = None
    resolve_pdf_join_backend = None
    pdf_join_self_test_pypdf = None
    PDF_JOIN_MODULE_AVAILABLE = False
    PDF_JOIN_IMPORT_ERROR = exc

if __package__:
    from .keyboard_shortcuts import KeyboardShortcutsDialog
    from .appearance import (
        configure_theme_root, retro_theme_resources, apply_retro_theme,
        apply_linspectacles_theme, restore_original_window_appearance,
        apply_dialog_appearance, install_dialog_theme_filter, uninstall_dialog_theme_filter,
        prepare_combo_popup,
    )
    from .version import APP_NAME, APP_VERSION
else:  # Retain direct internal entry when running this file as a script.
    from keyboard_shortcuts import KeyboardShortcutsDialog
    from appearance import (
        configure_theme_root, retro_theme_resources, apply_retro_theme,
        apply_linspectacles_theme, restore_original_window_appearance,
        apply_dialog_appearance, install_dialog_theme_filter, uninstall_dialog_theme_filter,
        prepare_combo_popup,
    )
    from version import APP_NAME, APP_VERSION

PDF_JOIN_DISABLED = False


APP_ID = "portapad"
DESKTOP_ID = "io.github.brunonlinespace.portapad"
GITHUB_URL = "https://github.com/pythoine/portapad"
ISSUES_URL = f"{GITHUB_URL}/issues"
ORGANIZATION_NAME = "brunonlinespace"
MAX_CONFIG_SIZE = 64 * 1024
MAX_FILE_SIZE = 512 * 1024 * 1024  # 512 MiB safety limit.
MAX_PAGE_COUNT = 10_000
MAX_PAGE_DIMENSION_POINTS = 20_000
MAX_PRINT_RENDER_DIMENSION = 4_096
MAX_BATCH_OPEN_FILES = 64
MAX_METADATA_DISPLAY_LENGTH = 4_096
MAX_RUNTIME_LOG_SIZE = 256 * 1024
MIN_ZOOM = 0.10
MAX_ZOOM = 8.00
ZOOM_STEP = math.sqrt(2.0)
OPEN_WINDOWS = set()


def register_window(window):
    """Keep every top-level Portapad window alive until Qt destroys it."""
    OPEN_WINDOWS.add(window)
    window.destroyed.connect(
        lambda _object=None, registered=window: OPEN_WINDOWS.discard(registered)
    )


def display_file_name(file_path):
    """Return a title-safe filename without invisible control characters."""
    name = os.path.basename(str(file_path))
    return "".join(
        character if unicodedata.category(character) not in {"Cc", "Cf"} else "�"
        for character in name
    )


def app_dialog_title(subject):
    """Return a Nuxpad-style title for every Portapad-owned dialog."""
    subject = str(subject).strip()
    suffix = f" — {APP_NAME}"
    return subject if subject.endswith(suffix) else f"{subject}{suffix}"


def show_message(parent, icon, title, text):
    """Show a plain-text message box so document data is never parsed as HTML."""
    dialog = QMessageBox(parent)
    dialog.setIcon(icon)
    dialog.setWindowTitle(app_dialog_title(title))
    dialog.setTextFormat(Qt.TextFormat.PlainText)
    dialog.setText(str(text))
    dialog.setStandardButtons(QMessageBox.StandardButton.Ok)
    return dialog.exec()


def confirm_message(parent, title, text):
    """Ask a destructive-action question without treating filenames as HTML."""
    dialog = QMessageBox(parent)
    dialog.setIcon(QMessageBox.Icon.Warning)
    dialog.setWindowTitle(app_dialog_title(title))
    dialog.setTextFormat(Qt.TextFormat.PlainText)
    dialog.setText(str(text))
    dialog.setStandardButtons(
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel
    )
    dialog.setDefaultButton(QMessageBox.StandardButton.Cancel)
    return dialog.exec() == QMessageBox.StandardButton.Yes


def platform_config_locations():
    """Return Portapad's native configuration directory and file path."""
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Roaming"
        )
        directory = os.path.join(
            os.path.abspath(os.path.expanduser(appdata)), ORGANIZATION_NAME, "Portapad"
        )
    else:
        xdg_config_home = os.path.expanduser(os.environ.get("XDG_CONFIG_HOME", ""))
        base = (
            xdg_config_home
            if xdg_config_home and os.path.isabs(xdg_config_home)
            else os.path.expanduser("~/.config")
        )
        directory = os.path.join(base, ORGANIZATION_NAME, APP_ID)
    return directory, os.path.join(directory, f"{APP_ID}.json")


def bounded_plain_text(value, limit=MAX_METADATA_DISPLAY_LENGTH):
    """Return bounded plain text suitable for labels and diagnostics."""
    text = str(value) if value is not None else ""
    text = "".join(
        character
        if character in "\n\t" or unicodedata.category(character) not in {"Cc", "Cf"}
        else "�"
        for character in text
    )
    if len(text) > limit:
        return text[: max(0, limit - 1)] + "…"
    return text


def runtime_error_log_path():
    """Return the private local log used for uncaught Python callback errors."""
    directory, _config_file = platform_config_locations()
    return os.path.join(directory, f"{APP_ID}-runtime-errors.log")


def write_runtime_error_log(exc_type, exc_value, exc_traceback):
    """Best-effort bounded logging for errors that escape Qt callbacks."""
    log_path = runtime_error_log_path()
    try:
        directory = os.path.dirname(log_path)
        os.makedirs(directory, mode=0o700, exist_ok=True)
        if os.name != "nt":
            try:
                os.chmod(directory, 0o700)
            except OSError:
                pass
        try:
            if os.path.getsize(log_path) >= MAX_RUNTIME_LOG_SIZE:
                os.replace(log_path, log_path + ".previous")
        except OSError:
            pass
        report = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(report[-MAX_RUNTIME_LOG_SIZE:])
            if not report.endswith("\n"):
                handle.write("\n")
        if os.name != "nt":
            try:
                os.chmod(log_path, 0o600)
            except OSError:
                pass
        return log_path
    except OSError:
        return None


def qt_exception_hook(exc_type, exc_value, exc_traceback):
    """Log uncaught Python Qt-callback errors and show one safe diagnostic."""
    traceback.print_exception(exc_type, exc_value, exc_traceback)
    log_path = write_runtime_error_log(exc_type, exc_value, exc_traceback)
    application = QApplication.instance()
    if application is None or getattr(application, "_portapad_error_notice_pending", False):
        return
    application._portapad_error_notice_pending = True
    summary = bounded_plain_text(f"{exc_type.__name__}: {exc_value}", 1_000)

    def notify():
        try:
            details = (
                "PortaPad caught an unexpected internal Python error. "
                "The current document may be left in an uncertain state.\n\n"
                f"{summary}"
            )
            if log_path:
                details += f"\n\nDiagnostic log: {log_path}"
            else:
                details += "\n\nDetails were printed to the terminal."
            show_message(
                QApplication.activeWindow(),
                QMessageBox.Icon.Critical,
                "Unexpected Internal Error",
                details,
            )
        except Exception:
            traceback.print_exc()
        finally:
            application._portapad_error_notice_pending = False

    try:
        QTimer.singleShot(0, notify)
    except RuntimeError:
        application._portapad_error_notice_pending = False


def legacy_config_file():
    """Return the former Porta preference path for one-time import."""
    if sys.platform == "win32":
        appdata = os.environ.get("APPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Roaming"
        )
        return os.path.join(
            os.path.abspath(os.path.expanduser(appdata)),
            ORGANIZATION_NAME, "Porta", "porta.json",
        )
    # The former Porta build used ~/.config directly and did not consult XDG_CONFIG_HOME.
    return os.path.expanduser("~/.config/brunonlinespace/porta/porta.json")


def configure_platform_identity():
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            f"{ORGANIZATION_NAME}.{APP_NAME}"
        )
    except (AttributeError, OSError):
        pass


def host_process_environment():
    """Return a clean environment for launching host desktop applications."""
    environment = os.environ.copy()
    if sys.platform == "win32":
        return environment
    if not (environment.get("APPDIR") or getattr(sys, "frozen", False)):
        return environment

    original_library_path = environment.pop("LD_LIBRARY_PATH_ORIG", None)
    if original_library_path in (None, "__PORTAPAD_UNSET__"):
        environment.pop("LD_LIBRARY_PATH", None)
    else:
        environment["LD_LIBRARY_PATH"] = original_library_path

    for variable in (
        "APPDIR", "APPIMAGE", "QT_PLUGIN_PATH", "QT_QPA_PLATFORM",
        "QT_QPA_PLATFORM_PLUGIN_PATH", "QT_QPA_PLATFORMTHEME",
        "QT_STYLE_OVERRIDE", "QML_IMPORT_PATH", "QML2_IMPORT_PATH",
        "PYTHONHOME", "PYTHONPATH", "PYTHONNOUSERSITE", "PYTHONUSERBASE",
        "PYTHONSTARTUP", "PYTHONPYCACHEPREFIX",
        "_PYI_APPLICATION_HOME_DIR", "_PYI_ARCHIVE_FILE",
        "_PYI_PARENT_PROCESS_LEVEL",
    ):
        environment.pop(variable, None)
    return environment


def open_with_host_application(file_path):
    """Open a local file without leaking bundled Qt library paths to the host app."""
    if sys.platform == "win32":
        return QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))

    if sys.platform == "darwin":
        command = ["open", "--", file_path]
    else:
        opener = shutil.which("xdg-open")
        if opener:
            command = [opener, file_path]
        else:
            opener = shutil.which("gio")
            if opener:
                command = [opener, "open", file_path]
            else:
                return QDesktopServices.openUrl(QUrl.fromLocalFile(file_path))

    try:
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=host_process_environment(),
            close_fds=True,
            start_new_session=True,
        )
    except OSError:
        return False
    return True


def open_url_with_host_application(url):
    """Open an HTTPS URL without leaking bundled Qt paths to the host browser."""
    parsed = QUrl(str(url))
    if not parsed.isValid() or parsed.scheme().lower() != "https":
        return False
    if sys.platform == "win32":
        return QDesktopServices.openUrl(parsed)

    if sys.platform == "darwin":
        command = ["open", "--", parsed.toString()]
    else:
        opener = shutil.which("xdg-open")
        if opener:
            command = [opener, parsed.toString()]
        else:
            opener = shutil.which("gio")
            if opener:
                command = [opener, "open", parsed.toString()]
            else:
                return QDesktopServices.openUrl(parsed)
    try:
        subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=host_process_environment(),
            close_fds=True,
            start_new_session=True,
        )
    except OSError:
        return False
    return True


def create_atomic_output_temp(destination, prefix=".portapad-output-", suffix=".tmp"):
    """Create an exclusive destination-side temp using normal 0666+umask permissions."""
    destination = os.path.abspath(os.path.expanduser(os.fspath(destination)))
    directory = os.path.dirname(destination) or "."
    os.makedirs(directory, exist_ok=True)
    flags = os.O_CREAT | os.O_EXCL | os.O_RDWR
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    for _ in range(128):
        candidate = os.path.join(directory, f"{prefix}{os.urandom(12).hex()}{suffix}")
        try:
            descriptor = os.open(candidate, flags, 0o666)
        except FileExistsError:
            continue
        os.close(descriptor)
        return candidate
    raise OSError("Could not create a unique temporary output file.")


def install_atomic_output(temporary, destination):
    """Atomically replace a user output while preserving an existing file mode."""
    temporary = os.path.abspath(os.path.expanduser(os.fspath(temporary)))
    destination = os.path.abspath(os.path.expanduser(os.fspath(destination)))
    try:
        existing_mode = stat.S_IMODE(os.stat(destination).st_mode)
    except FileNotFoundError:
        existing_mode = None
    if existing_mode is not None:
        os.chmod(temporary, existing_mode)
    os.replace(temporary, destination)


def rename_without_overwrite(old_path, new_path):
    """Rename a local file atomically without replacing an existing target."""
    if sys.platform == "win32":
        # Windows os.rename() already refuses to replace an existing target.
        os.rename(old_path, new_path)
        return

    if sys.platform.startswith("linux"):
        # Linux renameat2(RENAME_NOREPLACE) closes the check/rename race while
        # preserving normal rename semantics. Fall back when unavailable.
        import ctypes
        import errno

        try:
            library = ctypes.CDLL(None, use_errno=True)
            renameat2 = getattr(library, "renameat2", None)
        except (AttributeError, OSError):
            renameat2 = None

        if renameat2 is not None:
            renameat2.argtypes = (
                ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p,
                ctypes.c_uint,
            )
            renameat2.restype = ctypes.c_int
            result = renameat2(
                -100,  # AT_FDCWD
                os.fsencode(old_path),
                -100,
                os.fsencode(new_path),
                1,  # RENAME_NOREPLACE
            )
            if result == 0:
                return
            error_number = ctypes.get_errno()
            unsupported = {
                errno.ENOSYS,
                errno.EINVAL,
                getattr(errno, "ENOTSUP", errno.EINVAL),
                getattr(errno, "EOPNOTSUPP", errno.EINVAL),
            }
            if error_number not in unsupported:
                raise OSError(error_number, os.strerror(error_number), new_path)

    # Same-directory hard-link + unlink gives no-overwrite semantics on
    # POSIX filesystems where renameat2 is unavailable. If unlinking the old
    # name fails, make a best effort to roll back the new link.
    os.link(old_path, new_path, follow_symlinks=False)
    try:
        os.unlink(old_path)
    except OSError:
        try:
            os.unlink(new_path)
        except OSError:
            pass
        raise


def copy_file_without_overwrite(source_path, destination_path):
    """Copy a regular file without replacing a concurrently created target."""
    source_stat = os.stat(source_path)
    if not stat.S_ISREG(source_stat.st_mode):
        raise OSError("The source is not a regular file.")

    descriptor = os.open(
        destination_path,
        os.O_WRONLY | os.O_CREAT | os.O_EXCL,
        source_stat.st_mode & 0o777,
    )
    try:
        with open(source_path, "rb") as source, os.fdopen(descriptor, "wb") as target:
            descriptor = None
            shutil.copyfileobj(source, target, length=1024 * 1024)
            target.flush()
            os.fsync(target.fileno())
        try:
            shutil.copystat(source_path, destination_path, follow_symlinks=False)
        except OSError:
            pass
    except BaseException:
        if descriptor is not None:
            os.close(descriptor)
        try:
            os.unlink(destination_path)
        except OSError:
            pass
        raise


def resource_path(*parts):
    """Locate an asset in source, portable, frozen, or AppImage layouts."""
    candidates = []
    script_dir = os.path.dirname(os.path.abspath(__file__))
    executable_dir = os.path.dirname(os.path.abspath(sys.executable))
    frozen_root = getattr(sys, "_MEIPASS", "")
    appdir = os.environ.get("APPDIR", "")

    # Source tree and ordinary portable layouts.  The canonical normalized
    # tree keeps portapad.py at the program root beside assets/.  Retain the
    # former source/ layout as a compatibility fallback for older test trees.
    candidates.append(os.path.join(script_dir, *parts))
    candidates.append(os.path.join(script_dir, "assets", *parts))
    candidates.append(os.path.normpath(os.path.join(script_dir, "..", "assets", *parts)))

    # PyInstaller one-folder/one-file layouts.  __file__ is not guaranteed to
    # point at the add-data root on every PyInstaller release, so check the
    # documented extraction root and executable directory explicitly.
    if frozen_root:
        candidates.append(os.path.join(frozen_root, *parts))
    if getattr(sys, "frozen", False):
        candidates.append(os.path.join(executable_dir, *parts))
        candidates.append(os.path.join(executable_dir, "_internal", *parts))

    # AppImage-installed data.  The icon is also present in the standard
    # hicolor application-icon directory, independently of PyInstaller data.
    if appdir:
        candidates.append(os.path.join(appdir, *parts))
        candidates.append(os.path.join(appdir, "usr", "share", "portapad", *parts))
        if tuple(parts) in {("icons", "portapad.png"), ("icons", "portapad.svg")}:
            icon_name = parts[-1]
            if icon_name.endswith(".png"):
                for size in (512, 256, 128, 64, 48, 32, 24, 22, 16):
                    candidates.append(
                        os.path.join(
                            appdir,
                            "usr", "share", "icons", "hicolor",
                            f"{size}x{size}", "apps", icon_name,
                        )
                    )
                candidates.append(os.path.join(appdir, icon_name))
            else:
                candidates.append(
                    os.path.join(
                        appdir,
                        "usr", "share", "icons", "hicolor", "scalable", "apps",
                        icon_name,
                    )
                )

    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    return candidates[0] if candidates else ""


def appimage_theme_resources():
    appdir = os.environ.get("APPDIR")
    if not appdir:
        return {}
    base = os.path.join(appdir, "usr", "share", "portapad", "styles")
    resources = {
        "dark": os.path.join(base, "breeze-dark.qss"),
        "light": os.path.join(base, "breeze-light.qss"),
    }
    return resources if all(os.path.isfile(path) for path in resources.values()) else {}



class PdfJoinWorker(QThread):
    """Run the selected PDF join backend away from the GUI thread."""

    progress = pyqtSignal(int, int, object)
    succeeded = pyqtSignal(object)
    failed = pyqtSignal(str)
    cancelled = pyqtSignal()

    def __init__(self, paths, destination, backend, parent=None):
        super().__init__(parent)
        self.paths = list(paths)
        self.destination = destination
        self.backend = dict(backend)

    def run(self):
        try:
            result = create_joined_temp(
                self.paths,
                self.destination,
                self.backend,
                progress=lambda index, total, path: self.progress.emit(index, total, path),
                cancelled=self.isInterruptionRequested,
            )
        except PdfJoinCancelled:
            self.cancelled.emit()
        except Exception as exc:
            self.failed.emit(str(exc) or "The PDF join could not be completed.")
        else:
            self.succeeded.emit(result)


class JoinPdfsDialog(QDialog):
    """Arrange PDFs and join them through the runtime-selected optional backend."""

    def __init__(self, owner, backend, initial_paths=None, preload_current=True):
        super().__init__(owner)
        self.owner = owner
        self.backend = backend
        self.initial_paths = list(initial_paths) if initial_paths is not None else None
        self.preload_current = bool(preload_current)
        self._join_worker = None
        self._join_progress = None
        self._join_outcome = None
        self.setWindowTitle(app_dialog_title("Join PDFs"))
        self.setModal(True)
        self.resize(720, 430)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 14)
        layout.setSpacing(10)

        intro_text = (
            f"Backend: {backend['label']}. Add two or more PDFs, arrange them in the order you want, "
            "then create a new joined PDF. Source files are never modified."
        )
        if backend.get("note"):
            intro_text += f"\n\n{backend['note']}"
        intro = QLabel(intro_text, self)
        intro.setWordWrap(True)
        intro.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(intro)

        self.file_list = QListWidget(self)
        self.file_list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.file_list.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.file_list.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.file_list.setAlternatingRowColors(True)
        self.file_list.itemSelectionChanged.connect(self.update_controls)
        self.file_list.model().rowsMoved.connect(lambda *_args: self.update_controls())
        layout.addWidget(self.file_list, 1)

        controls = QHBoxLayout()
        controls.setSpacing(6)
        self.add_button = QPushButton("Add PDFs…", self)
        self.add_button.clicked.connect(self.choose_pdfs)
        controls.addWidget(self.add_button)
        self.remove_button = QPushButton("Remove", self)
        self.remove_button.clicked.connect(self.remove_selected)
        controls.addWidget(self.remove_button)
        self.up_button = QPushButton("Move Up", self)
        self.up_button.clicked.connect(lambda: self.move_current(-1))
        controls.addWidget(self.up_button)
        self.down_button = QPushButton("Move Down", self)
        self.down_button.clicked.connect(lambda: self.move_current(1))
        controls.addWidget(self.down_button)
        controls.addStretch(1)
        layout.addLayout(controls)

        self.summary_label = QLabel(self)
        self.summary_label.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.summary_label)
        self.open_result_check = QCheckBox("Open joined PDF when finished", self)
        self.open_result_check.setChecked(True)
        layout.addWidget(self.open_result_check)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel, parent=self)
        buttons.rejected.connect(self.reject)
        self.join_button = buttons.addButton("Join…", QDialogButtonBox.ButtonRole.AcceptRole)
        self.join_button.clicked.connect(self.join_pdfs)
        layout.addWidget(buttons)

        # Callers supply the exact initial order when initial_paths is provided.
        # File → Join PDFs… may otherwise preload the current document. Drag-to-join
        # builds an explicit list containing the active PDF first, then dropped PDFs.
        if self.initial_paths is not None:
            self.add_paths(self.initial_paths, quiet=False)
        elif self.preload_current and owner.file_path:
            self.add_paths([owner.file_path], quiet=True)
        self.update_controls()

    def _items(self):
        return [self.file_list.item(index) for index in range(self.file_list.count())]

    def _records(self):
        return [item.data(Qt.ItemDataRole.UserRole) for item in self._items()]

    def _qt_page_count(self, path):
        """Use a bounded local Qt event loop for validation, never processEvents()."""
        # Keep the verification document and its event helpers local. A
        # dialog-parented QPdfDocument can keep a Windows file handle alive
        # beyond this call, blocking the final atomic rename.
        document = QPdfDocument(None)
        loop = QEventLoop()
        timed_out = {"value": False}
        timer = QTimer()
        timer.setSingleShot(True)

        def finish_if_terminal(status):
            if status in (QPdfDocument.Status.Ready, QPdfDocument.Status.Error) and loop.isRunning():
                loop.quit()

        def timeout():
            timed_out["value"] = True
            if loop.isRunning():
                loop.quit()

        document.statusChanged.connect(finish_if_terminal)
        timer.timeout.connect(timeout)
        try:
            error = document.load(path)
            if document.status() not in (QPdfDocument.Status.Ready, QPdfDocument.Status.Error):
                timer.start(5000)
                loop.exec()
            timer.stop()
            if timed_out["value"]:
                raise ValueError("Qt PDF timed out while validating this PDF.")
            if document.status() != QPdfDocument.Status.Ready:
                current_error = document.error()
                if error == QPdfDocument.Error.IncorrectPassword or current_error == QPdfDocument.Error.IncorrectPassword:
                    raise ValueError("Encrypted/password-protected PDFs are not supported by Join PDFs.")
                raise ValueError("Qt PDF could not load this PDF for page-count validation.")
            pages = document.pageCount()
            if pages < 1:
                raise ValueError("The PDF contains no pages.")
            return int(pages)
        finally:
            timer.stop()
            try:
                document.close()
            finally:
                # Deterministically destroy the underlying Qt object before
                # the caller attempts os.replace() on Windows. deleteLater()
                # would leave the handle alive until a later event-loop turn.
                sip.delete(document)

    def _inspect_path(self, path):
        path = os.path.abspath(os.path.expanduser(os.fspath(path)))
        safe, reason = self.owner.inspect_pdf_file(path)
        if not safe:
            raise ValueError(reason)
        if inspect_join_file is None:
            raise ValueError(f"PDF join backend unavailable: {PDF_JOIN_IMPORT_ERROR}")
        record = inspect_join_file(path, max_file_size=MAX_FILE_SIZE)
        record["pages"] = self._qt_page_count(path)
        return record

    def choose_pdfs(self):
        paths, _ = QFileDialog.getOpenFileNames(
            self, app_dialog_title("Add PDFs to Join"),
            os.path.dirname(self.owner.file_path) if self.owner.file_path else "",
            "PDF Documents (*.pdf);;All Files (*)",
        )
        if paths:
            self.add_paths(paths)

    def add_paths(self, paths, quiet=False):
        problems = []
        for path in paths:
            if self.file_list.count() >= MAX_MERGE_FILES:
                problems.append(f"Only {MAX_MERGE_FILES} PDFs can be joined in one operation.")
                break
            try:
                record = self._inspect_path(path)
                records = self._records()
                pages_after = sum(item["pages"] for item in records) + record["pages"]
                bytes_after = sum(item["bytes"] for item in records) + record["bytes"]
                if pages_after > MAX_MERGE_PAGES:
                    raise ValueError(f"The selected set would exceed the {MAX_MERGE_PAGES:,}-page merge safety limit.")
                if bytes_after > MAX_MERGE_TOTAL_BYTES:
                    raise ValueError(
                        f"The selected set would exceed the {MAX_MERGE_TOTAL_BYTES // (1024 * 1024)} MiB aggregate merge safety limit."
                    )
                item = QListWidgetItem(
                    f"{display_file_name(record['path'])} — {record['pages']:,} "
                    f"page{'s' if record['pages'] != 1 else ''}"
                )
                item.setToolTip(html.escape(record["path"]))
                item.setData(Qt.ItemDataRole.UserRole, record)
                self.file_list.addItem(item)
            except Exception as exc:
                problems.append(f"{display_file_name(path)}: {exc}")
        self.update_controls()
        if problems and not quiet:
            message = "Some PDFs could not be added:\n\n" + "\n".join(problems[:8])
            if len(problems) > 8:
                message += f"\n…and {len(problems) - 8} more."
            show_message(self, QMessageBox.Icon.Warning, "Cannot Add PDF", message)

    def remove_selected(self):
        rows = sorted({self.file_list.row(item) for item in self.file_list.selectedItems()}, reverse=True)
        for row in rows:
            self.file_list.takeItem(row)
        self.update_controls()

    def move_current(self, delta):
        row = self.file_list.currentRow()
        target = row + int(delta)
        if row < 0 or target < 0 or target >= self.file_list.count():
            return
        item = self.file_list.takeItem(row)
        self.file_list.insertItem(target, item)
        self.file_list.setCurrentItem(item)
        self.update_controls()

    def update_controls(self):
        count = self.file_list.count()
        records = self._records()
        pages = sum(item["pages"] for item in records)
        total_bytes = sum(item["bytes"] for item in records)
        self.summary_label.setText(
            f"{count} PDF{'s' if count != 1 else ''} • {pages:,} pages • {total_bytes / (1024 * 1024):.1f} MiB"
        )
        joining = self._join_worker is not None and self._join_worker.isRunning()
        self.join_button.setEnabled(count >= 2 and not joining)
        self.add_button.setEnabled(not joining)
        selected = bool(self.file_list.selectedItems())
        self.remove_button.setEnabled(selected and not joining)
        row = self.file_list.currentRow()
        self.up_button.setEnabled(row > 0 and not joining)
        self.down_button.setEnabled(0 <= row < count - 1 and not joining)
        self.file_list.setEnabled(not joining)
        self.open_result_check.setEnabled(not joining)

    def join_pdfs(self):
        if self._join_worker is not None and self._join_worker.isRunning():
            return
        records = self._records()
        if len(records) < 2:
            return
        first = records[0]["path"]
        suggested = os.path.join(os.path.dirname(first), f"{Path(first).stem} joined.pdf")
        destination, _ = QFileDialog.getSaveFileName(
            self, app_dialog_title("Save Joined PDF"), suggested,
            "PDF Documents (*.pdf);;All Files (*)",
        )
        if not destination:
            return
        destination = os.path.abspath(os.path.expanduser(destination))
        if not destination.lower().endswith(".pdf"):
            destination += ".pdf"
        normalized_destination = os.path.normcase(destination)
        if any(os.path.normcase(record["path"]) == normalized_destination for record in records):
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Join PDFs",
                "The joined output cannot replace one of its source PDFs. Choose a different filename.",
            )
            return
        if os.path.exists(destination) and not confirm_message(
            self, "Replace PDF", f"Replace existing file?\n\n{destination}"
        ):
            return

        expected_pages = sum(record["pages"] for record in records)
        progress = QProgressDialog("Joining PDFs…", "Cancel", 0, len(records) + 1, self)
        progress.setWindowTitle(app_dialog_title("Join PDFs"))
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setMinimumDuration(0)
        progress.setAutoClose(False)
        progress.setAutoReset(False)
        progress.setValue(0)

        worker = PdfJoinWorker(
            [record["path"] for record in records], destination, self.backend, self
        )
        self._join_worker = worker
        self._join_progress = progress

        def report(index, total, path):
            if path:
                progress.setLabelText(f"Adding {display_file_name(path)}…")
            else:
                progress.setLabelText("Joining and verifying PDF…")
            progress.setValue(min(index, total))

        worker.progress.connect(report)
        worker.succeeded.connect(
            lambda result: self._record_join_success(result, destination, expected_pages)
        )
        worker.failed.connect(self._record_join_failure)
        worker.cancelled.connect(self._record_join_cancelled)
        worker.finished.connect(self._join_finished)
        progress.canceled.connect(worker.requestInterruption)
        self.update_controls()
        worker.start()

    def _record_join_success(self, result, destination, expected_pages):
        # PdfJoinWorker.run() emits its terminal outcome immediately before the
        # QThread itself finishes. Only record the result here. Final verification,
        # installation, progress-dialog cleanup and user-facing UI are performed
        # from _join_finished(), after the thread is definitively stopped. This
        # avoids re-entrancy through _qt_page_count()'s local event loop.
        if self._join_outcome is None:
            self._join_outcome = (
                "success",
                result,
                destination,
                expected_pages,
                self.open_result_check.isChecked(),
            )

    def _record_join_failure(self, message):
        if self._join_outcome is None:
            self._join_outcome = (
                "failure",
                message or "The PDF join could not be completed.",
            )

    def _record_join_cancelled(self):
        if self._join_outcome is None:
            self._join_outcome = ("cancelled",)

    def _finalize_join_success(self, result, destination, expected_pages, open_result):
        temporary = result.get("temporary")
        try:
            actual_pages = self._qt_page_count(temporary)
            if actual_pages != expected_pages:
                raise PdfJoinError(
                    f"Joined PDF verification failed: expected {expected_pages} pages, got {actual_pages}."
                )
            if install_joined_output is None:
                raise PdfJoinError("The joined-output installer is unavailable.")
            install_joined_output(temporary, destination)
            result["temporary"] = None
            result["pages"] = actual_pages
        except PdfJoinInstallError as exc:
            # The output passed the Qt page-count check. Do not destroy the
            # verified result merely because Windows (or a network filesystem)
            # prevented the final atomic rename.
            message = str(exc)
            if temporary and os.path.isfile(temporary):
                message += (
                    "\n\nThe verified joined PDF was retained for recovery at:\n"
                    f"{temporary}\n\nRequested destination:\n{destination}"
                )
            else:
                message += f"\n\nRequested destination:\n{destination}"
            self._present_join_failure(message)
            return
        except Exception as exc:
            if temporary and os.path.exists(temporary):
                try:
                    os.remove(temporary)
                except OSError:
                    pass
            self._present_join_failure(str(exc))
            return

        progress = self._join_progress
        if progress is not None:
            progress.setValue(progress.maximum())
            progress.close()
        self._present_join_success(result, destination, open_result)

    def _present_join_success(self, result, destination, open_result):
        skipped_annotations = result.get("annotations_skipped", [])
        self.accept()
        status_suffix = ""
        if skipped_annotations:
            status_suffix = (
                f" Compatibility mode omitted annotations from "
                f"{len(skipped_annotations)} source PDF(s)."
            )
        self.owner.app_status_bar.showMessage(
            f"Joined {result['files']} PDFs ({result['pages']:,} pages) into "
            f"{display_file_name(destination)} using {result['backend_label']}."
            f"{status_suffix}", 12000
        )
        if skipped_annotations:
            names = "\n".join(
                f"• {display_file_name(path)}" for path in skipped_annotations[:8]
            )
            if len(skipped_annotations) > 8:
                names += f"\n• …and {len(skipped_annotations) - 8} more"
            show_message(
                self.owner,
                QMessageBox.Icon.Warning,
                "Joined with Compatibility Fallback",
                "The PDFs were joined successfully, but pypdf could not safely copy "
                "annotations from the following source PDF(s), so links, comments, "
                "form widgets, or other annotations from those source PDFs may have "
                f"been omitted while page content was preserved:\n\n{names}",
            )
        if open_result:
            self.owner.load_file(destination)

    def _present_join_failure(self, message):
        progress = self._join_progress
        if progress is not None:
            progress.close()
        show_message(
            self,
            QMessageBox.Icon.Critical,
            "Join PDFs Failed",
            message or "The PDF join could not be completed.",
        )

    def _present_join_cancelled(self):
        progress = self._join_progress
        if progress is not None:
            progress.close()
        self.owner.app_status_bar.showMessage("PDF joining cancelled.", 5000)

    def _join_finished(self):
        worker = self._join_worker
        progress = self._join_progress
        outcome = self._join_outcome

        # The worker is stopped now. Disconnect the progress dialog before any
        # nested validation event loop can run, and keep both Python references
        # alive until all terminal UI handling has completed.
        if progress is not None and worker is not None:
            try:
                progress.canceled.disconnect(worker.requestInterruption)
            except (TypeError, RuntimeError):
                pass
            progress.setCancelButton(None)
            progress.setLabelText("Verifying joined PDF…")

        self._join_worker = None
        self._join_outcome = None
        self.update_controls()

        try:
            if not outcome:
                self._present_join_failure("The PDF join worker finished without reporting a result.")
            elif outcome[0] == "success":
                self._finalize_join_success(*outcome[1:])
            elif outcome[0] == "failure":
                self._present_join_failure(outcome[1])
            elif outcome[0] == "cancelled":
                self._present_join_cancelled()
            else:
                self._present_join_failure("The PDF join worker returned an unknown result.")
        finally:
            self._join_progress = None
            if worker is not None:
                worker.deleteLater()

    def reject(self):
        if self._join_worker is not None and self._join_worker.isRunning():
            self._join_worker.requestInterruption()
            return
        super().reject()

class DropPdfView(QPdfView):
    """Desktop-oriented Single Page QPdfView with safe PDF drops and mouse zoom."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._zoom_angle_remainder = 0
        self._zoom_pixel_remainder = 0
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls() and any(url.isLocalFile() for url in mime.urls()):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        mime = event.mimeData()
        if mime.hasUrls() and any(url.isLocalFile() for url in mime.urls()):
            event.acceptProposedAction()
        else:
            super().dragMoveEvent(event)

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        files = [path for path in paths if os.path.isfile(path)]
        owner = self.window()
        if files and hasattr(owner, "open_dropped_files"):
            owner.open_dropped_files(files, modifiers=event.modifiers())
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def event(self, event):
        """Reserve unmodified Left/Right for whole-page desktop navigation."""
        if (
            event.type() == QEvent.Type.ShortcutOverride
            and event.modifiers() == Qt.KeyboardModifier.NoModifier
            and event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right)
        ):
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if event.modifiers() == Qt.KeyboardModifier.NoModifier:
            owner = self.window()
            if event.key() == Qt.Key.Key_Left and hasattr(owner, "previous_page"):
                owner.previous_page()
                event.accept()
                return
            if event.key() == Qt.Key.Key_Right and hasattr(owner, "next_page"):
                owner.next_page()
                event.accept()
                return
        super().keyPressEvent(event)

    def wheelEvent(self, event):
        """Use Ctrl+mouse-wheel for zoom; ordinary wheel input remains native."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            angle_delta = event.angleDelta().y()
            if angle_delta:
                self._zoom_angle_remainder += angle_delta
                steps = int(self._zoom_angle_remainder / 120)
                self._zoom_angle_remainder -= steps * 120
            else:
                self._zoom_pixel_remainder += event.pixelDelta().y()
                steps = int(self._zoom_pixel_remainder / 40)
                self._zoom_pixel_remainder -= steps * 40
            owner = self.window()
            if steps and hasattr(owner, "zoom_from_wheel"):
                owner.zoom_from_wheel(steps)
            event.accept()
            return
        super().wheelEvent(event)


class RetroZoomPopupDelegate(QStyledItemDelegate):
    """Draw one selection surface, without nested native text/focus highlights.

    The Retro Qt style was painting the selected row and a second highlight
    behind its text. Draw only the simple text-only zoom rows ourselves in
    Chicago95/Raleigh; retain Qt's native item painting in modern themes.
    """

    def __init__(self, combo):
        super().__init__(combo)
        self.combo = combo

    def paint(self, painter, option, index):
        owner = self.combo.window()
        retro = bool(getattr(owner, "retro_theme", False) and
                     getattr(owner, "retro_resources", None) and
                     owner.effective_shell_theme() in ("dark", "light"))
        if not retro:
            super().paint(painter, option, index)
            return
        option = QStyleOptionViewItem(option)
        option.state &= ~QStyle.StateFlag.State_HasFocus
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        enabled = bool(option.state & QStyle.StateFlag.State_Enabled)
        painter.save()
        try:
            painter.fillRect(option.rect,
                             option.palette.highlight() if selected else option.palette.base())
            painter.setPen((option.palette.highlightedText().color() if selected
                            else option.palette.text().color()) if enabled else
                           option.palette.color(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text))
            painter.setFont(option.font)
            painter.drawText(option.rect.adjusted(4, 0, -4, 0),
                             Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                             str(index.data(Qt.ItemDataRole.DisplayRole) or ""))
        finally:
            painter.restore()


class ZoomSelector(QComboBox):
    """Compact editable zoom selector used by the Nuxpad-style toolbar."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(True)
        self.setObjectName("zoomSelector")
        self.setMinimumWidth(92)
        self.setMaximumWidth(120)
        self.view().setItemDelegate(RetroZoomPopupDelegate(self))
        for text in (
            "Fit Width", "Fit Page", "25%", "50%", "75%", "100%",
            "125%", "150%", "200%", "300%", "400%",
        ):
            self.addItem(text)

    def showPopup(self):
        # Share palette/ownership safeguards with the shortcut selector, but
        # keep the editable zoom field and its original Retro row delegate.
        if not isinstance(self.view().itemDelegate(), RetroZoomPopupDelegate):
            self.view().setItemDelegate(RetroZoomPopupDelegate(self))
        prepare_combo_popup(self)
        super().showPopup()
        self.update()

    def hidePopup(self):
        super().hidePopup()
        self.update()

    def paintEvent(self, event):
        """Reproduce Beespector 0.2.3's theme-specific raised Retro arrow bevel.

        Keep Qt's original combo/arrow artwork and editable zoom field.
        Modern appearances are entirely delegated to the existing Qt painter.
        """
        super().paintEvent(event)
        owner = self.window()
        retro = bool(getattr(owner, "retro_theme", False) and
                     getattr(owner, "retro_resources", None))
        theme = owner.effective_shell_theme() if retro else None
        if theme not in ("dark", "light"):
            return
        option = QStyleOptionComboBox()
        self.initStyleOption(option)
        rect = self.style().subControlRect(
            QStyle.ComplexControl.CC_ComboBox, option,
            QStyle.SubControl.SC_ComboBoxArrow, self,
        )
        if rect.width() < 5 or rect.height() < 5:
            return
        pressed = self.view().isVisible() or bool(option.state & QStyle.StateFlag.State_On)
        face, light, shadow, dark = (
            ("#232424", "#434444", "#111111", "#000000")
            if theme == "dark" else
            ("#c0c0c0", "#ffffff", "#808080", "#000000")
        )
        edges = ((shadow, shadow), (face, face)) if pressed else ((face, dark), (light, shadow))
        painter = QPainter(self)
        try:
            for inset, (top_left, bottom_right) in enumerate(edges):
                edge = rect.adjusted(inset, inset, -inset, -inset)
                painter.setPen(QColor(top_left))
                painter.drawLine(edge.bottomLeft(), edge.topLeft())
                painter.drawLine(edge.topLeft(), edge.topRight())
                painter.setPen(QColor(bottom_right))
                painter.drawLine(edge.topRight(), edge.bottomRight())
                painter.drawLine(edge.bottomRight(), edge.bottomLeft())
        finally:
            painter.end()


class Portapad(QMainWindow):
    def __init__(self, initial_file=None):
        super().__init__()
        self.setObjectName("PortapadWindow")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, True)
        install_dialog_theme_filter()
        register_window(self)

        self.file_path = None
        self.pending_file_path = None
        self._page_selector_internal_change = False
        self._zoom_selector_internal_change = False
        self._password_attempts = 0
        self._password_prompt_active = False
        self._status_processing_scheduled = False
        self._is_closing = False
        self.about_dialog = None
        self.about_details_label = None
        self.about_details_html = ""
        self.shortcuts_dialog = None
        self.icon_bindings = []
        self.config_directory, self.config_file = platform_config_locations()
        self.legacy_config_file = legacy_config_file()
        configure_theme_root(Path(resource_path("themes", "linspectacles-dark.qss")).parent)
        self.retro_resources = retro_theme_resources()
        requested_theme = os.environ.get(
            "PORTAPAD_APPIMAGE_THEME", os.environ.get("PORTA_APPIMAGE_THEME", "")
        ).strip().lower()
        # The AppImage's historical --appimage-theme=system override remains
        # available for one launch; ordinary preference choices are Dark/Light.
        self.appimage_theme_override = (
            requested_theme if requested_theme in ("dark", "light", "system") else None
        )
        self._applying_shell_theme = False
        self._shell_theme_ready = False
        self._shell_theme_timer = QTimer(self)
        self._shell_theme_timer.setSingleShot(True)
        self._shell_theme_timer.timeout.connect(self._apply_queued_shell_theme)
        self.load_preferences()

        self.resize(900, 650)
        self.setMinimumSize(680, 460)
        self.setAcceptDrops(True)
        icon_path = resource_path("icons", "portapad.png")
        if not os.path.isfile(icon_path):
            icon_path = resource_path("icons", "portapad.svg")
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.build_ui()
        self.bind_shortcuts()
        self.apply_preferences()
        self.apply_shell_theme()
        self._shell_theme_ready = True
        self.update_title()
        self.update_document_controls()

        if initial_file:
            self.load_file(initial_file)

    # ---------- Preferences ----------
    @staticmethod
    def default_preferences():
        return {
            "show_status_bar": True,
            "use_app_menu": True,
            "layout_mode": 1,
            "drop_open_mode": "active_window",
            "default_zoom": "fit_width",
            # Native PDF Contents sidebar; hidden by default.
            "show_contents": False,
            "contents_width": 280,
            "appimage_theme": "dark",
            "application_theme": "dark",
            "retro_theme": False,
        }

    @classmethod
    def normalise_preferences(cls, data):
        preferences = cls.default_preferences()
        if not isinstance(data, dict):
            return preferences
        if isinstance(data.get("show_status_bar"), bool):
            preferences["show_status_bar"] = data["show_status_bar"]
        if isinstance(data.get("use_app_menu"), bool):
            preferences["use_app_menu"] = data["use_app_menu"]
        layout_mode = data.get("layout_mode")
        if isinstance(layout_mode, int) and not isinstance(layout_mode, bool):
            # Preserve the old toolbar edge when migrating legacy saved layouts.
            if layout_mode == 0:
                preferences["layout_mode"] = 0
            elif layout_mode in (1, 3):
                preferences["layout_mode"] = 1
            elif layout_mode in (2, 4):
                preferences["layout_mode"] = 2
        # Drag-to-join is now a momentary Ctrl+drop gesture, not a persisted
        # App Drag and Drop mode. Legacy join_pdfs therefore migrates safely to
        # the default active-window behaviour.
        if data.get("drop_open_mode") in ("active_window", "new_window"):
            preferences["drop_open_mode"] = data["drop_open_mode"]
        if data.get("default_zoom") in ("fit_width", "fit_page", "100"):
            preferences["default_zoom"] = data["default_zoom"]
        # Legacy page/reader-mode preferences are intentionally ignored: 1.1.0 is Single Page only.
        if isinstance(data.get("show_contents"), bool):
            preferences["show_contents"] = data["show_contents"]
        contents_width = data.get("contents_width")
        if isinstance(contents_width, int) and not isinstance(contents_width, bool):
            preferences["contents_width"] = max(180, min(1200, contents_width))
        saved_theme = str(data.get("application_theme", data.get("appimage_theme", "dark"))).lower()
        if saved_theme in ("dark", "light"):
            preferences["appimage_theme"] = saved_theme  # backward compatible key
            preferences["application_theme"] = saved_theme
        preferences["retro_theme"] = data.get("retro_theme") is True
        return preferences

    @staticmethod
    def read_preferences_file(file_path):
        try:
            with open(file_path, "rb") as handle:
                raw_preferences = handle.read(MAX_CONFIG_SIZE + 1)
            if len(raw_preferences) > MAX_CONFIG_SIZE:
                raise ValueError("The preferences file is too large.")
            data = json.loads(raw_preferences.decode("utf-8"))
            if not isinstance(data, dict):
                raise TypeError("The preferences root must be an object.")
            return data
        except (OSError, ValueError, TypeError, RecursionError, json.JSONDecodeError):
            return None

    def preference_snapshot(self):
        return {
            "show_status_bar": self.show_status_bar,
            "use_app_menu": self.use_app_menu,
            "layout_mode": self.layout_mode,
            "drop_open_mode": self.drop_open_mode,
            "default_zoom": self.default_zoom,
            "show_contents": self.show_contents,
            "contents_width": self.contents_width,
            "appimage_theme": self.application_theme,
            "application_theme": self.application_theme,
            "retro_theme": self.retro_theme,
        }

    def load_preferences(self):
        source_file = self.config_file
        imported_legacy_preferences = False
        if not os.path.isfile(source_file) and os.path.isfile(self.legacy_config_file):
            source_file = self.legacy_config_file
            imported_legacy_preferences = True

        data = self.read_preferences_file(source_file)
        preferences = self.normalise_preferences(data)
        for key, value in preferences.items():
            setattr(self, key, value)

        if imported_legacy_preferences and data is not None:
            self.save_preferences()

    def save_preferences(self, updates=None):
        # Each window can remain open for a long time. When a single setting is
        # changed, merge only that setting into the latest on-disk preferences
        # so another window cannot overwrite newer choices with stale values.
        if updates:
            existing = self.read_preferences_file(self.config_file)
            data = (
                self.normalise_preferences(existing)
                if existing is not None
                else self.preference_snapshot()
            )
            data.update(updates)
        else:
            data = self.preference_snapshot()
        data = self.normalise_preferences(data)

        temporary = None
        descriptor = None
        try:
            os.makedirs(self.config_directory, mode=0o700, exist_ok=True)
            if os.name != "nt":
                try:
                    os.chmod(self.config_directory, 0o700)
                except OSError:
                    pass
            descriptor, temporary = tempfile.mkstemp(
                prefix=".portapad-", suffix=".json.tmp",
                dir=self.config_directory, text=True,
            )
            if os.name != "nt":
                os.chmod(temporary, 0o600)
            with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
                descriptor = None
                json.dump(data, handle, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary, self.config_file)
            temporary = None
        except OSError:
            pass
        finally:
            if descriptor is not None:
                try:
                    os.close(descriptor)
                except OSError:
                    pass
            if temporary:
                try:
                    os.remove(temporary)
                except OSError:
                    pass

    # ---------- UI ----------
    def build_ui(self):
        central = QWidget(self)
        central.setObjectName("centralWidget")
        self.setCentralWidget(central)
        self.main_layout = QVBoxLayout(central)
        self.main_layout.setContentsMargins(6, 6, 6, 6)
        self.main_layout.setSpacing(6)

        self.toolbar = QWidget(self)
        self.toolbar.setObjectName("toolbar")
        self.toolbar_layout = QHBoxLayout(self.toolbar)
        self.toolbar_layout.setContentsMargins(0, 0, 0, 0)
        self.toolbar_layout.setSpacing(6)
        self.main_layout.addWidget(self.toolbar)

        self.app_menu_bar = self.menuBar()
        self.app_menu_bar.clear()
        self.make_file_menu()
        self.make_navigation_menu()
        self.make_view_menu()
        self.make_help_menu()

        self.menu_buttons_container = QWidget(self.toolbar)
        self.menu_buttons_layout = QHBoxLayout(self.menu_buttons_container)
        self.menu_buttons_layout.setContentsMargins(0, 0, 0, 0)
        self.menu_buttons_layout.setSpacing(6)
        self.menu_buttons_container.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)
        self.menu_buttons = []
        for label, menu in (
            ("File", self.file_menu),
            ("Navigate", self.navigation_menu),
            ("View", self.view_menu),
            ("Help", self.help_menu),
        ):
            button = QToolButton(self.menu_buttons_container)
            button.setText(label)
            button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            button.setMenu(menu)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            self.menu_buttons_layout.addWidget(button)
            self.menu_buttons.append(button)

        # Permanent Contents shortcut immediately after the toolbar menu-button group.
        # Menu Only hides File/Navigate/View/Help, but this show/hide control remains.
        self.contents_button = QToolButton(self.toolbar)
        self.contents_button.setText("Contents")
        self.contents_button.setToolTip("Show or hide Contents")
        self.contents_button.setCheckable(True)
        self.contents_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.contents_button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.contents_button.toggled.connect(self.set_contents_visible)

        self.zoom_controls = QWidget(self.toolbar)
        self.zoom_controls_layout = QHBoxLayout(self.zoom_controls)
        self.zoom_controls_layout.setContentsMargins(0, 0, 0, 0)
        self.zoom_controls_layout.setSpacing(6)
        self.zoom_controls.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)

        self.zoom_out_button = QToolButton(self.zoom_controls)
        self.bind_portable_icon(self.zoom_out_button, "zoom-out", QStyle.StandardPixmap.SP_ArrowDown)
        self.zoom_out_button.setToolTip("Zoom out")
        self.zoom_out_button.clicked.connect(self.zoom_out)
        self.zoom_controls_layout.addWidget(self.zoom_out_button)

        self.zoom_selector = ZoomSelector(self.zoom_controls)
        self.zoom_selector.currentTextChanged.connect(self.zoom_text_changed)
        self.zoom_selector.lineEdit().editingFinished.connect(self.zoom_editing_finished)
        self.zoom_controls_layout.addWidget(self.zoom_selector)

        self.zoom_in_button = QToolButton(self.zoom_controls)
        self.bind_portable_icon(self.zoom_in_button, "zoom-in", QStyle.StandardPixmap.SP_ArrowUp)
        self.zoom_in_button.setToolTip("Zoom in")
        self.zoom_in_button.clicked.connect(self.zoom_in)
        self.zoom_controls_layout.addWidget(self.zoom_in_button)


        self.page_controls = QWidget(self.toolbar)
        self.page_controls_layout = QHBoxLayout(self.page_controls)
        self.page_controls_layout.setContentsMargins(0, 0, 0, 0)
        self.page_controls_layout.setSpacing(6)
        self.page_controls.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Preferred)

        self.previous_page_button = QToolButton(self.page_controls)
        self.bind_portable_icon(self.previous_page_button, "go-previous", QStyle.StandardPixmap.SP_ArrowBack)
        self.previous_page_button.setToolTip("Previous page")
        self.previous_page_button.clicked.connect(self.previous_page)
        self.page_controls_layout.addWidget(self.previous_page_button)

        self.page_selector = QSpinBox(self.page_controls)
        self.page_selector.setObjectName("pageSelector")
        self.page_selector.setRange(1, 1)
        self.page_selector.setPrefix("Page ")
        self.page_selector.setSuffix(" / 0")
        self.page_selector.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.page_selector.setMinimumWidth(112)
        self.page_selector.valueChanged.connect(self.page_selected)
        self.page_controls_layout.addWidget(self.page_selector)

        self.next_page_button = QToolButton(self.page_controls)
        self.bind_portable_icon(self.next_page_button, "go-next", QStyle.StandardPixmap.SP_ArrowForward)
        self.next_page_button.setToolTip("Next page")
        self.next_page_button.clicked.connect(self.next_page)
        self.page_controls_layout.addWidget(self.next_page_button)

        self.arrange_toolbar_controls()

        self.document = QPdfDocument(self)
        self.document.statusChanged.connect(self.on_document_status_changed)
        self.document.pageCountChanged.connect(self.on_page_count_changed)

        self.pdf_view = DropPdfView(self)
        self.pdf_view.setObjectName("pdfView")
        self.pdf_view.setDocument(self.document)
        # Portapad 1.1.0 is deliberately and permanently Single Page.
        self.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)
        self.pdf_view.setDocumentMargins(QMargins(12, 12, 12, 12))
        self.pdf_view.setPageSpacing(10)

        # Native PDF outline model. Portapad never reparses or invents headings:
        # this exposes only bookmarks/table-of-contents data embedded in the PDF.
        self.contents_model = QPdfBookmarkModel(self)
        self.contents_model.setDocument(self.document)
        self.contents_model.modelReset.connect(self.update_contents_empty_state)
        self.contents_model.rowsInserted.connect(lambda *_args: self.update_contents_empty_state())
        self.contents_model.rowsRemoved.connect(lambda *_args: self.update_contents_empty_state())

        self.contents_panel = QWidget(self)
        self.contents_panel.setObjectName("contentsPanel")
        self.contents_panel.setMinimumWidth(180)
        self.contents_panel.setMaximumWidth(1200)
        contents_layout = QVBoxLayout(self.contents_panel)
        contents_layout.setContentsMargins(0, 0, 0, 0)
        contents_layout.setSpacing(6)

        contents_header = QWidget(self.contents_panel)
        contents_header_layout = QHBoxLayout(contents_header)
        contents_header_layout.setContentsMargins(8, 6, 4, 0)
        contents_header_layout.setSpacing(6)
        contents_title = QLabel("Contents", contents_header)
        contents_title.setTextFormat(Qt.TextFormat.PlainText)
        contents_header_layout.addWidget(contents_title)
        contents_header_layout.addStretch(1)
        self.contents_close_button = QToolButton(contents_header)
        self.contents_close_button.setText("×")
        self.contents_close_button.setIconSize(QSize(16, 16))
        self.contents_close_button.setToolTip("Hide Contents")
        self.contents_close_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.contents_close_button.clicked.connect(lambda: self.set_contents_visible(False))
        contents_header_layout.addWidget(self.contents_close_button)
        contents_layout.addWidget(contents_header)

        self.contents_tree = QTreeView(self.contents_panel)
        self.contents_tree.setObjectName("contentsTree")
        self.contents_tree.setHeaderHidden(True)
        self.contents_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.contents_tree.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.contents_tree.setUniformRowHeights(True)
        self.contents_tree.setModel(self.contents_model)
        self.contents_tree.clicked.connect(self.navigate_to_contents_index)
        contents_layout.addWidget(self.contents_tree, 1)

        self.contents_empty_label = QLabel("Open a PDF to view its contents.", self.contents_panel)
        self.contents_empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.contents_empty_label.setWordWrap(True)
        self.contents_empty_label.setTextFormat(Qt.TextFormat.PlainText)
        self.contents_empty_label.setContentsMargins(14, 14, 14, 14)
        contents_layout.addWidget(self.contents_empty_label, 1)

        self.reader_splitter = QSplitter(Qt.Orientation.Horizontal, self)
        self.reader_splitter.setObjectName("readerSplitter")
        self.reader_splitter.setChildrenCollapsible(False)
        # Elastic Contents resize: move only the splitter rubber band while dragging,
        # then resize the PDF viewport once when the handle is released.
        self.reader_splitter.setOpaqueResize(False)
        self.reader_splitter.addWidget(self.contents_panel)
        self.reader_splitter.addWidget(self.pdf_view)
        self.reader_splitter.setStretchFactor(0, 0)
        self.reader_splitter.setStretchFactor(1, 1)
        self.reader_splitter.splitterMoved.connect(self.on_contents_splitter_moved)
        self.main_layout.addWidget(self.reader_splitter, 1)

        self._contents_width_save_timer = QTimer(self)
        self._contents_width_save_timer.setSingleShot(True)
        self._contents_width_save_timer.setInterval(250)
        self._contents_width_save_timer.timeout.connect(self.save_contents_width)
        self.update_contents_empty_state()

        navigator = self.pdf_view.pageNavigator()
        navigator.currentPageChanged.connect(self.on_current_page_changed)
        navigator.backAvailableChanged.connect(self.back_action.setEnabled)
        navigator.forwardAvailableChanged.connect(self.forward_action.setEnabled)
        self.pdf_view.zoomFactorChanged.connect(self.on_zoom_factor_changed)

        self.app_status_bar = self.statusBar()
        self.app_status_bar.setSizeGripEnabled(True)
        self.path_label = QLabel("No document", self.app_status_bar)
        self.path_label.setTextFormat(Qt.TextFormat.PlainText)
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.app_status_bar.addWidget(self.path_label, 1)
        self.page_status_label = QLabel("Page: 0 / 0", self.app_status_bar)
        self.zoom_status_label = QLabel("Zoom: 100%", self.app_status_bar)
        self.app_status_bar.addPermanentWidget(self.page_status_label)
        self.app_status_bar.addPermanentWidget(self.zoom_status_label)

        # Match Nuxpad and Pytshpad: menu buttons do not show a secondary
        # dropdown triangle because the whole button already opens its menu.
        # Shell themes own the menu-indicator rule; keep native styling otherwise.

    @staticmethod
    def tint_icon(icon, colour):
        tinted_icon = QIcon()
        sizes = icon.availableSizes() or (QSize(16, 16), QSize(22, 22), QSize(24, 24), QSize(32, 32))
        for size in sizes:
            pixmap = icon.pixmap(size)
            if pixmap.isNull():
                continue
            tinted = QPixmap(pixmap.size())
            tinted.fill(Qt.GlobalColor.transparent)
            painter = QPainter(tinted)
            painter.drawPixmap(0, 0, pixmap)
            painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
            painter.fillRect(tinted.rect(), colour)
            painter.end()
            tinted_icon.addPixmap(tinted)
        return tinted_icon if not tinted_icon.isNull() else icon

    def portable_icon(self, theme_name, fallback):
        if self.retro_theme and self.retro_resources and self.effective_shell_theme() in ("dark", "light"):
            folder = "raleigh-dark" if self.effective_shell_theme() == "dark" else "chicago95"
            asset = Path(resource_path("themes", folder, "toolbar-icons", f"{theme_name}.png"))
            if asset.is_file():
                return QIcon(str(asset))
        icon = QIcon.fromTheme(theme_name)
        if icon.isNull():
            icon = self.style().standardIcon(fallback)
        theme = self.effective_shell_theme()
        if theme == "dark":
            return self.tint_icon(icon, QColor("#eff0f1"))
        if theme == "light":
            return self.tint_icon(icon, QColor("#232629"))
        return icon

    def bind_portable_icon(self, target, theme_name, fallback):
        target.setIcon(self.portable_icon(theme_name, fallback))
        self.icon_bindings.append((target, theme_name, fallback))

    def refresh_portable_icons(self):
        for target, theme_name, fallback in tuple(self.icon_bindings):
            try:
                target.setIcon(self.portable_icon(theme_name, fallback))
            except RuntimeError:
                pass
        retro = bool(self.retro_theme and self.retro_resources and self.effective_shell_theme() in ("dark", "light"))
        if retro:
            folder = "raleigh-dark" if self.effective_shell_theme() == "dark" else "chicago95"
            close_asset = Path(resource_path("themes", folder, "toolbar-icons", "close.png"))
            if close_asset.is_file():
                self.contents_close_button.setText("")
                self.contents_close_button.setIcon(QIcon(str(close_asset)))
        else:
            self.contents_close_button.setIcon(QIcon())
            self.contents_close_button.setText("×")
        # Keep every main toolbar control at 32 px, including menu/Contents
        # buttons as well as zoom/page controls, across all four shell themes.
        # The independent Contents sidebar Close button is intentionally excluded.
        for widget in (*self.menu_buttons, self.contents_button,
                       self.zoom_out_button, self.zoom_selector, self.zoom_in_button,
                       self.previous_page_button, self.page_selector, self.next_page_button):
            widget.setFixedHeight(32)

    def add_menu_action(self, menu, label, callback, shortcut=None, checkable=False):
        """Add a text-only menu action; Portapad deliberately uses no menu icons."""
        action = QAction(label, self, checkable=checkable)
        action.setIconVisibleInMenu(False)
        action.triggered.connect(callback)
        if shortcut:
            action.setShortcut(shortcut)
        menu.addAction(action)
        return action

    def make_file_menu(self):
        menu = QMenu("&File", self)
        self.file_menu = menu
        self.app_menu_bar.addMenu(menu)

        # Open, Close Document and Join PDFs form one uninterrupted group.
        self.open_action = self.add_menu_action(menu, "Open…", self.open_file, QKeySequence("Ctrl+O"))
        self.close_document_action = self.add_menu_action(
            menu, "Close Document", self.close_document, QKeySequence("Ctrl+W")
        )
        # PDF joining is optional for source-portable users.
        # --disable-pdf-join hides it entirely for this run.
        self.join_pdfs_action = self.add_menu_action(
            menu,
            "Join PDFs…",
            lambda _checked=False: self.show_join_pdfs_dialog(),
            QKeySequence("Ctrl+J"),
        )
        self.join_pdfs_action.setVisible(not PDF_JOIN_DISABLED)
        menu.addSeparator()

        # Match MaqaronyPad 1.2.10's More Actions ordering, preserving
        # the existing file operation handlers.
        self.more_actions_menu = menu.addMenu("More Actions")
        self.duplicate_action = self.add_menu_action(
            self.more_actions_menu, "Duplicate File",
            self.duplicate_current_file, QKeySequence("Ctrl+D"),
        )
        self.rename_action = self.add_menu_action(
            self.more_actions_menu, "Rename…",
            self.rename_current_file, QKeySequence("F2"),
        )
        self.delete_action = self.add_menu_action(
            self.more_actions_menu, "Delete File",
            self.delete_current_file,
        )
        self.more_actions_menu.addSeparator()
        self.external_action = self.add_menu_action(
            self.more_actions_menu, "Open Externally",
            self.open_externally, QKeySequence("Ctrl+E"),
        )
        self.folder_action = self.add_menu_action(
            self.more_actions_menu, "Open Containing Folder",
            self.open_containing_folder, QKeySequence("Ctrl+F"),
        )
        self.more_actions_menu.addSeparator()
        self.properties_action = self.add_menu_action(
            self.more_actions_menu, "Properties",
            self.show_document_properties, QKeySequence("F4"),
        )

        # Printing is deliberately kept outside More Actions and separated
        # from it, matching the requested File-menu structure.
        menu.addSeparator()
        self.print_action = self.add_menu_action(
            menu, "Print…", self.print_document, QKeySequence("Ctrl+P")
        )
        menu.addSeparator()
        self.new_window_action = self.add_menu_action(menu, "New Window", self.new_window, QKeySequence("Ctrl+Shift+N"))
        self.exit_action = self.add_menu_action(menu, "Exit", self.close, QKeySequence("Ctrl+Q"))

    def make_navigation_menu(self):
        menu = QMenu("&Navigate", self)
        self.navigation_menu = menu
        self.app_menu_bar.addMenu(menu)

        # Page movement precedes Back/Forward history; direct navigation is last.
        # The unmodified arrow keys belong to the PDF view while it has focus.
        self.previous_page_action = self.add_menu_action(
            menu, "Previous Page\tLeft Arrow", self.previous_page
        )
        self.next_page_action = self.add_menu_action(
            menu, "Next Page\tRight Arrow", self.next_page
        )
        menu.addSeparator()
        self.back_action = self.add_menu_action(
            menu, "Back", self.go_back, QKeySequence("Alt+Left")
        )
        self.forward_action = self.add_menu_action(
            menu, "Forward", self.go_forward, QKeySequence("Alt+Right")
        )
        self.back_action.setEnabled(False)
        self.forward_action.setEnabled(False)
        menu.addSeparator()
        self.goto_page_action = self.add_menu_action(menu, "Go To Page…\tG", self.go_to_page)

    def make_view_menu(self):
        menu = QMenu("&View", self)
        self.view_menu = menu
        self.app_menu_bar.addMenu(menu)

        self.contents_action = QAction("Contents", self, checkable=True)
        self.contents_action.setText("Contents\tC")  # Hint only: C belongs to PDF viewer.
        self.contents_action.setIconVisibleInMenu(False)
        self.contents_action.triggered.connect(self.set_contents_visible)
        menu.addAction(self.contents_action)

        self.status_bar_action = QAction("Status Bar", self, checkable=True)
        self.status_bar_action.setIconVisibleInMenu(False)
        self.status_bar_action.triggered.connect(self.toggle_status_bar)
        menu.addAction(self.status_bar_action)
        menu.addSeparator()

        self.zoom_in_action = self.add_menu_action(menu, "Zoom In", self.zoom_in, QKeySequence("Ctrl+="))
        self.zoom_out_action = self.add_menu_action(menu, "Zoom Out", self.zoom_out, QKeySequence("Ctrl+-"))
        self.actual_size_action = self.add_menu_action(menu, "Actual Size", self.actual_size, QKeySequence("Ctrl+0"))
        menu.addSeparator()
        self.fit_width_action = self.add_menu_action(menu, "Fit Width\tW", self.fit_width)
        self.fit_page_action = self.add_menu_action(menu, "Fit Page\tP", self.fit_page)
        menu.addSeparator()

        self.app_menu_action = QAction("Menu Only", self, checkable=True)
        self.app_menu_action.setIconVisibleInMenu(False)
        self.app_menu_action.triggered.connect(self.toggle_menu_style)
        menu.addAction(self.app_menu_action)

        toolbar_menu = menu.addMenu("Toolbar")
        self.layout_group = QActionGroup(self)
        self.layout_group.setExclusive(True)
        self.layout_actions = {}
        for mode, label in ((1, "Top"), (2, "Bottom"), (0, "Disabled")):
            action = QAction(label, self, checkable=True)
            action.setIconVisibleInMenu(False)
            action.triggered.connect(
                lambda _checked=False, selected=mode: self.set_layout_mode(selected)
            )
            self.layout_group.addAction(action)
            toolbar_menu.addAction(action)
            self.layout_actions[mode] = action

        menu.addSeparator()
        theme_menu = menu.addMenu("App Theme")
        self.theme_group = QActionGroup(self)
        self.theme_group.setExclusive(True)
        self.theme_actions = {}
        for selected, label in (("dark", "Dark"), ("light", "Light")):
            action = QAction(label, self, checkable=True)
            action.setIconVisibleInMenu(False)
            action.triggered.connect(
                lambda _checked=False, value=selected: self.set_application_theme(value)
            )
            self.theme_group.addAction(action)
            theme_menu.addAction(action)
            self.theme_actions[selected] = action
        theme_menu.addSeparator()
        self.retro_theme_action = QAction("Chicago95/Raleigh", self, checkable=True)
        self.retro_theme_action.setIconVisibleInMenu(False)
        self.retro_theme_action.setEnabled(bool(self.retro_resources))
        self.retro_theme_action.triggered.connect(self.set_retro_theme)
        theme_menu.addAction(self.retro_theme_action)

        drag_drop_menu = menu.addMenu("App Drag-and-Drop")
        self.behaviour_group = QActionGroup(self)
        self.behaviour_group.setExclusive(True)
        self.drop_behaviour_actions = {}
        for mode, label in (
            ("active_window", "Opens on Active Window"),
            ("new_window", "Opens on New Window"),
        ):
            action = QAction(label, self, checkable=True)
            action.setIconVisibleInMenu(False)
            action.triggered.connect(
                lambda _checked=False, selected=mode: self.set_drop_open_mode(selected)
            )
            self.behaviour_group.addAction(action)
            drag_drop_menu.addAction(action)
            self.drop_behaviour_actions[mode] = action

    def make_help_menu(self):
        menu = QMenu("&Help", self)
        self.help_menu = menu
        self.app_menu_bar.addMenu(menu)
        self.documentation_action = self.add_menu_action(
            menu, "Documentation", self.open_documentation, QKeySequence("F1")
        )
        self.keyboard_shortcuts_action = self.add_menu_action(
            menu, "Keyboard Shortcuts", self.show_keyboard_shortcuts_dialog,
            QKeySequence("Ctrl+Shift+/"),
        )
        menu.addSeparator()
        self.add_menu_action(menu, "GitHub Repository", self.open_github_repository)
        self.add_menu_action(menu, "Report an Issue", self.report_an_issue)
        menu.addSeparator()
        about_action = self.add_menu_action(menu, f"About {APP_NAME}", self.show_about_dialog)
        about_action.setMenuRole(QAction.MenuRole.AboutRole)

    def bind_shortcuts(self):
        # Unmodified single-letter reading shortcuts are scoped to the PDF view.
        self.view_shortcuts = []
        for sequence, callback in (
            ("G", self.go_to_page),
            ("C", lambda: self.set_contents_visible(not self.show_contents)),
            ("P", self.fit_page),
            ("W", self.fit_width),
        ):
            shortcut = QShortcut(QKeySequence(sequence), self.pdf_view)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(callback)
            self.view_shortcuts.append(shortcut)

    def apply_preferences(self):
        self.status_bar_action.setChecked(self.show_status_bar)
        self.contents_action.setChecked(self.show_contents)
        self.app_menu_action.setChecked(self.use_app_menu if self.layout_mode != 0 else True)
        self.sync_theme_actions()
        for mode, action in self.layout_actions.items():
            action.setChecked(mode == self.layout_mode)
        for mode, action in self.drop_behaviour_actions.items():
            action.setChecked(mode == self.drop_open_mode)
        self.apply_menu_style()
        self.app_status_bar.setVisible(self.show_status_bar)
        self.apply_contents_visibility(persist=False)
        self.apply_layout_mode()
        if self.default_zoom == "fit_page":
            self.fit_page(persist=False)
        elif self.default_zoom == "100":
            self.actual_size(persist=False)
        else:
            self.fit_width(persist=False)

    def effective_shell_theme(self):
        if self.appimage_theme_override == "system":
            return None
        return self.appimage_theme_override or self.application_theme

    def sync_theme_actions(self):
        for theme, action in self.theme_actions.items():
            action.blockSignals(True)
            action.setChecked(theme == (self.effective_shell_theme() or self.application_theme))
            action.blockSignals(False)
        self.retro_theme_action.blockSignals(True)
        self.retro_theme_action.setChecked(self.retro_theme and bool(self.retro_resources))
        self.retro_theme_action.blockSignals(False)

    def apply_shell_theme(self):
        if self._is_closing or self._applying_shell_theme:
            return
        self._applying_shell_theme = True
        try:
            selected = self.effective_shell_theme()
            self.setProperty("portapadShellTheme", selected or "system")
            if selected is None:
                restore_original_window_appearance(self)
            elif self.retro_theme and self.retro_resources:
                apply_retro_theme(self, selected, self.retro_resources)
            else:
                apply_linspectacles_theme(self, selected)
            # The PDF renderer's authored pages remain untouched by the shell QSS.
            # Refresh retained dialogs; future dialogs inherit the theme on Show.
            for dialog in self.findChildren(QDialog):
                apply_dialog_appearance(dialog, self)
            self.sync_theme_actions()
            self.refresh_portable_icons()
            self.update_about_attribution_colours()
        finally:
            self._applying_shell_theme = False

    def _apply_queued_shell_theme(self):
        if self._is_closing:
            return
        if QApplication.activePopupWidget() is not None:
            self._shell_theme_timer.start(20)
            return
        self.apply_shell_theme()

    def _queue_host_appearance_refresh(self):
        if (getattr(self, "_shell_theme_ready", False)
                and not getattr(self, "_applying_shell_theme", True)
                and not getattr(self, "_is_closing", True)):
            self._shell_theme_timer.start(0)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.Type.PaletteChange, QEvent.Type.StyleChange,
                            QEvent.Type.FontChange, QEvent.Type.ApplicationPaletteChange,
                            QEvent.Type.ApplicationFontChange):
            self._queue_host_appearance_refresh()

    def set_application_theme(self, selected):
        if selected not in ("dark", "light"):
            return
        os.environ.pop("PORTAPAD_APPIMAGE_THEME", None)
        os.environ.pop("PORTA_APPIMAGE_THEME", None)
        for window in tuple(OPEN_WINDOWS):
            if window._is_closing:
                continue
            window.application_theme = selected
            window.appimage_theme = selected
            window.appimage_theme_override = None
            window.sync_theme_actions()
            window._shell_theme_timer.start(0)
        self.save_preferences({"application_theme": selected, "appimage_theme": selected})

    def set_retro_theme(self, checked):
        if not self.retro_resources:
            return
        for window in tuple(OPEN_WINDOWS):
            if window._is_closing:
                continue
            window.retro_theme = bool(checked)
            window.sync_theme_actions()
            window._shell_theme_timer.start(0)
        self.save_preferences({"retro_theme": bool(checked)})

    def toggle_menu_style(self, checked):
        self.use_app_menu = bool(checked)
        self.apply_menu_style()
        self.save_preferences({"use_app_menu": self.use_app_menu})

    def apply_menu_style(self):
        self.app_menu_bar.setVisible(self.use_app_menu or self.layout_mode == 0)
        self.app_menu_action.setEnabled(self.layout_mode != 0)
        self.app_menu_action.setChecked(self.use_app_menu or self.layout_mode == 0)
        self.menu_buttons_container.setVisible(not self.use_app_menu and self.layout_mode != 0)

    def toggle_status_bar(self, checked):
        self.show_status_bar = bool(checked)
        self.app_status_bar.setVisible(self.show_status_bar)
        self.save_preferences({"show_status_bar": self.show_status_bar})

    def set_drop_open_mode(self, mode):
        if mode not in ("active_window", "new_window"):
            return
        self.drop_open_mode = mode
        for key, action in self.drop_behaviour_actions.items():
            action.setChecked(key == mode)
        self.save_preferences({"drop_open_mode": self.drop_open_mode})

    def update_contents_empty_state(self):
        """Show native bookmark hierarchy, or a quiet document-specific empty state."""
        if not hasattr(self, "contents_model"):
            return
        ready = self.document.status() == QPdfDocument.Status.Ready
        has_contents = ready and self.contents_model.rowCount() > 0
        self.contents_tree.setVisible(has_contents)
        self.contents_empty_label.setVisible(not has_contents)
        if not ready:
            self.contents_empty_label.setText("Open a PDF to view its contents.")
        elif not has_contents:
            self.contents_empty_label.setText("This PDF has no table of contents.")

    def navigate_to_contents_index(self, index):
        """Navigate to a PDF bookmark while preserving Portapad's active zoom."""
        if not index.isValid() or self.document.status() != QPdfDocument.Status.Ready:
            return
        try:
            page = int(index.data(int(QPdfBookmarkModel.Role.Page)))
        except (TypeError, ValueError):
            return
        if page < 0 or page >= self.document.pageCount():
            return
        location = index.data(int(QPdfBookmarkModel.Role.Location))
        if not isinstance(location, QPointF):
            location = QPointF()
        navigator = self.pdf_view.pageNavigator()
        # Deliberately ignore QPdfBookmarkModel.Role.Zoom: Contents navigation
        # must not rewrite Fit Width/Fit Page/custom zoom chosen by the reader.
        navigator.jump(page, location, navigator.currentZoom())
        self.pdf_view.setFocus()

    def set_contents_visible(self, visible):
        self.show_contents = bool(visible)
        self.apply_contents_visibility(persist=True)

    def update_contents_surfaces(self):
        for surface in (
            getattr(self, "contents_action", None),
            getattr(self, "contents_button", None),
        ):
            if surface is not None:
                surface.blockSignals(True)
                surface.setChecked(self.show_contents)
                surface.blockSignals(False)

    def apply_contents_visibility(self, *, persist=False):
        """Show/hide the native PDF Contents pane without touching reader state."""
        if not hasattr(self, "contents_panel"):
            return
        self.update_contents_surfaces()
        if self.show_contents:
            self.contents_panel.show()
            self.restore_contents_splitter_width()
            # Preference application can happen before the top-level window has
            # its final geometry; settle the saved width once on the next turn.
            QTimer.singleShot(0, self.settle_contents_splitter)
        else:
            if self.contents_panel.isVisible() and self.contents_panel.width() >= 180:
                self.contents_width = self.contents_panel.width()
            self.contents_panel.hide()

        self.update_contents_empty_state()
        if persist:
            self.save_preferences({
                "show_contents": self.show_contents,
                "contents_width": self.contents_width,
            })

    def restore_contents_splitter_width(self):
        if not self.show_contents or not self.contents_panel.isVisible():
            return
        total = self.reader_splitter.width()
        if total <= 0:
            return
        max_sidebar = max(180, total - 180)
        desired = max(180, min(int(self.contents_width), max_sidebar))
        self.reader_splitter.setSizes([desired, max(1, total - desired)])

    def settle_contents_splitter(self):
        if self.show_contents and self.contents_panel.isVisible():
            self.restore_contents_splitter_width()

    def on_contents_splitter_moved(self, _position, _index):
        if not self.show_contents or not self.contents_panel.isVisible():
            return
        width = self.contents_panel.width()
        if width >= 180:
            self.contents_width = max(180, min(1200, width))
            self._contents_width_save_timer.start()

    def save_contents_width(self):
        if self.show_contents:
            self.save_preferences({"contents_width": self.contents_width})

    def arrange_toolbar_controls(self):
        # Keep the perennial Single Page reading toolbar simple:
        # Menus on the left, then Zoom and Page controls right-aligned.
        while self.toolbar_layout.count():
            self.toolbar_layout.takeAt(0)

        self.toolbar_layout.addWidget(
            self.menu_buttons_container, 0, Qt.AlignmentFlag.AlignLeft
        )
        self.toolbar_layout.addWidget(
            self.contents_button, 0, Qt.AlignmentFlag.AlignLeft
        )
        self.toolbar_layout.addStretch(1)
        self.toolbar_layout.addWidget(
            self.zoom_controls, 0, Qt.AlignmentFlag.AlignRight
        )
        self.toolbar_layout.addWidget(
            self.page_controls, 0, Qt.AlignmentFlag.AlignRight
        )

    def set_layout_mode(self, mode):
        if mode not in (0, 1, 2):
            return
        self.layout_mode = mode
        for key, action in self.layout_actions.items():
            action.setChecked(key == mode)
        self.apply_layout_mode()
        self.save_preferences({"layout_mode": self.layout_mode})

    def apply_layout_mode(self):
        self.main_layout.removeWidget(self.toolbar)
        self.main_layout.removeWidget(self.reader_splitter)
        self.arrange_toolbar_controls()

        if self.layout_mode == 2:
            self.main_layout.addWidget(self.reader_splitter, 1)
            self.main_layout.addWidget(self.toolbar)
        else:
            self.main_layout.addWidget(self.toolbar)
            self.main_layout.addWidget(self.reader_splitter, 1)
        self.toolbar.setVisible(self.layout_mode != 0)
        self.apply_menu_style()  # Disabled must never hide the only way to restore the toolbar.

    # ---------- Optional PDF joining ----------
    def show_join_pdfs_dialog(self, initial_paths=None, preload_current=True):
        if PDF_JOIN_DISABLED:
            return
        if not PDF_JOIN_MODULE_AVAILABLE or resolve_pdf_join_backend is None:
            show_message(
                self, QMessageBox.Icon.Warning, "Join PDFs Unavailable",
                f"The PDF joining helper could not be loaded.\n\n{PDF_JOIN_IMPORT_ERROR}",
            )
            return
        backend = resolve_pdf_join_backend()
        if backend is None:
            show_message(
                self, QMessageBox.Icon.Information, "Join PDFs Unavailable", backend_help_text()
            )
            return
        dialog = JoinPdfsDialog(
            self,
            backend,
            initial_paths=initial_paths,
            preload_current=preload_current,
        )
        dialog.exec()

    # ---------- Document loading ----------
    @staticmethod
    def inspect_pdf_file(file_path):
        try:
            file_path = os.fspath(file_path)
            file_stat = os.stat(file_path)
            if not stat.S_ISREG(file_stat.st_mode):
                return False, "The selected path is not a regular file."
            if not file_path.lower().endswith(".pdf"):
                return False, f"{APP_NAME} {APP_VERSION} opens PDF files only."
            if file_stat.st_size > MAX_FILE_SIZE:
                return False, (
                    f"The file is larger than {APP_NAME}'s "
                    f"{MAX_FILE_SIZE // (1024 * 1024)} MiB safety limit."
                )
            with open(file_path, "rb") as handle:
                signature = handle.read(5)
            if signature != b"%PDF-":
                return False, "The file does not begin with a valid PDF signature."
        except (OSError, ValueError) as exc:
            return False, f"Could not inspect the file:\n{exc}"
        return True, ""

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, app_dialog_title("Open PDF"), "", "PDF Documents (*.pdf);;All Files (*)"
        )
        if file_path:
            self.load_file(file_path)

    def _wait_for_document_terminal(self, document, timeout_ms=10000):
        """Wait for one candidate QPdfDocument without polling/processEvents()."""
        status = document.status()
        if status in (QPdfDocument.Status.Ready, QPdfDocument.Status.Error):
            return status

        loop = QEventLoop(self)
        timer = QTimer(self)
        timer.setSingleShot(True)
        timed_out = {"value": False}

        def status_changed(current):
            if current in (QPdfDocument.Status.Ready, QPdfDocument.Status.Error) and loop.isRunning():
                loop.quit()

        def timeout():
            timed_out["value"] = True
            if loop.isRunning():
                loop.quit()

        document.statusChanged.connect(status_changed)
        timer.timeout.connect(timeout)
        try:
            timer.start(timeout_ms)
            loop.exec()
        finally:
            timer.stop()
            try:
                document.statusChanged.disconnect(status_changed)
            except (TypeError, RuntimeError):
                pass
        if timed_out["value"]:
            return None
        return document.status()

    @staticmethod
    def _document_error_message(error):
        error_messages = {
            QPdfDocument.Error.FileNotFound: "The PDF file could not be found.",
            QPdfDocument.Error.InvalidFileFormat: "The file is not a valid PDF document.",
            QPdfDocument.Error.UnsupportedSecurityScheme: "This PDF uses an unsupported security scheme.",
            QPdfDocument.Error.Unknown: "Qt PDF could not load this document.",
        }
        return error_messages.get(error, "The PDF could not be opened.")

    def load_file(self, file_path, show_error=True):
        """Validate a candidate document first; keep the current PDF until success."""
        file_path = os.path.abspath(os.path.expanduser(str(file_path)))
        safe, reason = self.inspect_pdf_file(file_path)
        if not safe:
            if show_error:
                show_message(self, QMessageBox.Icon.Warning, "Cannot Open PDF", reason)
            return False

        candidate = QPdfDocument(self)
        password_attempts = 0
        try:
            error = candidate.load(file_path)
            while True:
                status = self._wait_for_document_terminal(candidate)
                current_error = candidate.error()
                if status == QPdfDocument.Status.Ready:
                    break
                if status is None:
                    if show_error:
                        show_message(
                            self,
                            QMessageBox.Icon.Critical,
                            "Failed to Open PDF",
                            "Qt PDF timed out while opening this document.",
                        )
                    return False
                if (
                    error == QPdfDocument.Error.IncorrectPassword
                    or current_error == QPdfDocument.Error.IncorrectPassword
                ):
                    if password_attempts >= 3:
                        if show_error:
                            show_message(
                                self,
                                QMessageBox.Icon.Critical,
                                "Password Required",
                                "The PDF could not be unlocked after three attempts.",
                            )
                        return False
                    password, accepted = QInputDialog.getText(
                        self,
                        app_dialog_title("Password Required"),
                        "Enter the password for this PDF:",
                        QLineEdit.EchoMode.Password,
                    )
                    if not accepted:
                        return False
                    password_attempts += 1
                    candidate.setPassword(password)
                    error = candidate.load(file_path)
                    continue
                if show_error:
                    show_message(
                        self,
                        QMessageBox.Icon.Critical,
                        "Failed to Open PDF",
                        self._document_error_message(current_error),
                    )
                return False

            page_count = candidate.pageCount()
            if page_count > MAX_PAGE_COUNT:
                if show_error:
                    show_message(
                        self,
                        QMessageBox.Icon.Warning,
                        "PDF Too Large",
                        f"{display_file_name(file_path)} contains {page_count:,} pages.\n\n"
                        f"{APP_NAME} {APP_VERSION} limits documents to {MAX_PAGE_COUNT:,} pages.",
                    )
                return False
            oversized_page = self.first_oversized_page(page_count, document=candidate)
            if oversized_page is not None:
                if show_error:
                    show_message(
                        self,
                        QMessageBox.Icon.Warning,
                        "Unsupported Page Dimensions",
                        f"Page {oversized_page + 1:,} in {display_file_name(file_path)} exceeds "
                        f"{MAX_PAGE_DIMENSION_POINTS:,} points in width or height.",
                    )
                return False

            old_document = self.document
            try:
                old_document.statusChanged.disconnect(self.on_document_status_changed)
            except (TypeError, RuntimeError):
                pass
            try:
                old_document.pageCountChanged.disconnect(self.on_page_count_changed)
            except (TypeError, RuntimeError):
                pass

            self.document = candidate
            candidate = None
            self.document.statusChanged.connect(self.on_document_status_changed)
            self.document.pageCountChanged.connect(self.on_page_count_changed)
            self.pdf_view.setDocument(self.document)
            self.contents_model.setDocument(self.document)
            old_document.close()
            old_document.deleteLater()

            self.file_path = file_path
            self.pending_file_path = None
            self._password_attempts = 0
            self.path_label.setText(file_path)
            self.path_label.setToolTip(html.escape(file_path))
            self.on_document_ready()
            return True
        finally:
            if candidate is not None:
                candidate.close()
                candidate.deleteLater()

    def on_document_status_changed(self, _status):
        """Coalesce Qt PDF status signals and process them outside signal delivery."""
        if self._is_closing or self._status_processing_scheduled:
            return
        self._status_processing_scheduled = True
        QTimer.singleShot(0, self.process_document_status)

    def process_document_status(self):
        self._status_processing_scheduled = False
        if self._is_closing:
            return
        status = self.document.status()
        if status == QPdfDocument.Status.Ready:
            # A queued Ready notification can outlive the load operation that
            # produced it. Do not replace an already-finalised path with None.
            if self.pending_file_path is None:
                self.update_document_controls()
                return
            page_count = self.document.pageCount()
            if page_count > MAX_PAGE_COUNT:
                path = self.pending_file_path
                self.reset_document_state()
                show_message(
                    self,
                    QMessageBox.Icon.Warning,
                    "PDF Too Large",
                    f"{display_file_name(path or '')} contains {page_count:,} pages.\n\n"
                    f"{APP_NAME} {APP_VERSION} limits documents to {MAX_PAGE_COUNT:,} pages.",
                )
                return
            oversized_page = self.first_oversized_page(page_count)
            if oversized_page is not None:
                path = self.pending_file_path
                self.reset_document_state()
                show_message(
                    self,
                    QMessageBox.Icon.Warning,
                    "Unsupported Page Dimensions",
                    f"Page {oversized_page + 1:,} in {display_file_name(path or '')} exceeds "
                    f"{MAX_PAGE_DIMENSION_POINTS:,} points in width or height.",
                )
                return
            self.file_path = self.pending_file_path
            self.pending_file_path = None
            self._password_attempts = 0
            self.on_document_ready()
        elif status == QPdfDocument.Status.Error:
            self.handle_document_error(self.document.error())

    def first_oversized_page(self, page_count, document=None):
        """Return the first page with unreasonable dimensions, or None."""
        document = document or self.document
        for page_number in range(page_count):
            page_size = document.pagePointSize(page_number)
            width = page_size.width()
            height = page_size.height()
            if (
                not math.isfinite(width)
                or not math.isfinite(height)
                or width <= 0
                or height <= 0
                or width > MAX_PAGE_DIMENSION_POINTS
                or height > MAX_PAGE_DIMENSION_POINTS
            ):
                return page_number
        return None

    def on_document_ready(self):
        # A candidate QPdfDocument is fully loaded before its signals are connected
        # to the window, so pageCountChanged may already have fired. Initialize the
        # page indicator explicitly when the validated document is swapped in.
        page_count = self.document.pageCount()
        self.on_page_count_changed(page_count)
        self.update_contents_empty_state()

        # Defensive invariant: every newly swapped-in document stays Single Page.
        self.pdf_view.setPageMode(QPdfView.PageMode.SinglePage)
        navigator = self.pdf_view.pageNavigator()
        navigator.clear()
        if page_count > 0:
            navigator.jump(0, QPointF(), navigator.currentZoom())
            current_page = max(0, min(navigator.currentPage(), page_count - 1))
            self.on_current_page_changed(current_page)
        if self.default_zoom == "fit_page":
            self.fit_page(persist=False)
        elif self.default_zoom == "100":
            self.actual_size(persist=False)
        else:
            self.fit_width(persist=False)
        self.update_title()
        self.update_document_controls()
        self.pdf_view.setFocus()

    def handle_document_error(self, error):
        if self._is_closing:
            return
        if error == QPdfDocument.Error.IncorrectPassword:
            self.prompt_for_password()
            return
        error_messages = {
            QPdfDocument.Error.FileNotFound: "The PDF file could not be found.",
            QPdfDocument.Error.InvalidFileFormat: "The file is not a valid PDF document.",
            QPdfDocument.Error.UnsupportedSecurityScheme: "This PDF uses an unsupported security scheme.",
            QPdfDocument.Error.Unknown: "Qt PDF could not load this document.",
        }
        message = error_messages.get(error, "The PDF could not be opened.")
        # Reset before entering a modal dialog so stale status/model signals
        # cannot operate on the failed document through the nested event loop.
        self.reset_document_state()
        show_message(self, QMessageBox.Icon.Critical, "Failed to Open PDF", message)

    def prompt_for_password(self):
        if not self.pending_file_path or self._password_prompt_active or self._is_closing:
            return
        self._password_prompt_active = True
        deferred_error = None
        try:
            if self._password_attempts >= 3:
                self.reset_document_state()
                show_message(
                    self,
                    QMessageBox.Icon.Critical,
                    "Password Required",
                    "The PDF could not be unlocked after three attempts.",
                )
                return
            password, accepted = QInputDialog.getText(
                self,
                app_dialog_title("Password Required"),
                "Enter the password for this PDF:",
                QLineEdit.EchoMode.Password,
            )
            if not accepted:
                self.reset_document_state()
                return
            self._password_attempts += 1
            pending = self.pending_file_path
            self.document.setPassword(password)
            error = self.document.load(pending)
            if error not in (PDF_NO_ERROR, QPdfDocument.Error.DataNotYetAvailable):
                if self.document.status() != QPdfDocument.Status.Error:
                    deferred_error = error
        finally:
            self._password_prompt_active = False

        if deferred_error is not None and not self._is_closing:
            QTimer.singleShot(0, lambda error=deferred_error: self.handle_document_error(error))

    def reset_document_state(self):
        """Clear the document and every UI field that can retain stale state."""
        self.document.close()
        self.file_path = None
        self.pending_file_path = None
        self._password_attempts = 0
        self.page_selector.setRange(1, 1)
        self.page_selector.setSuffix(" / 0")
        self.path_label.setText("No document")
        self.path_label.setToolTip("No document")
        self.update_contents_empty_state()
        self.update_title()
        self.update_document_controls()

    def close_document(self):
        self.reset_document_state()

    def new_window(self, file_path=None):
        if isinstance(file_path, bool):
            file_path = None
        window = Portapad(file_path)
        window.show()
        return window

    # ---------- Navigation and zoom ----------
    def page_selected(self, value):
        if self._page_selector_internal_change or self.document.pageCount() <= 0:
            return
        page = max(0, min(value - 1, self.document.pageCount() - 1))
        navigator = self.pdf_view.pageNavigator()
        navigator.jump(page, QPointF(), navigator.currentZoom())

    def on_current_page_changed(self, page):
        page_count = self.document.pageCount()
        displayed = page + 1 if page_count else 0
        self._page_selector_internal_change = True
        self.page_selector.setValue(max(1, displayed))
        self._page_selector_internal_change = False
        self.page_status_label.setText(f"Page: {displayed:,} / {page_count:,}")
        self.update_document_controls()

    def on_page_count_changed(self, count):
        self._page_selector_internal_change = True
        self.page_selector.setRange(1, max(1, count))
        self.page_selector.setSuffix(f" / {count:,}")
        self._page_selector_internal_change = False
        self.update_document_controls()

    def previous_page(self):
        if self.document.pageCount() <= 0:
            return
        nav = self.pdf_view.pageNavigator()
        target = max(0, nav.currentPage() - 1)
        nav.jump(target, QPointF(), nav.currentZoom())

    def next_page(self):
        if self.document.pageCount() <= 0:
            return
        nav = self.pdf_view.pageNavigator()
        target = min(self.document.pageCount() - 1, nav.currentPage() + 1)
        nav.jump(target, QPointF(), nav.currentZoom())

    def go_to_page(self):
        count = self.document.pageCount()
        if count <= 0:
            return
        current = self.pdf_view.pageNavigator().currentPage() + 1
        page, accepted = QInputDialog.getInt(
            self, app_dialog_title("Go To Page"), "Page:", current, 1, count, 1
        )
        if accepted:
            navigator = self.pdf_view.pageNavigator()
            navigator.jump(page - 1, QPointF(), navigator.currentZoom())

    def go_back(self):
        self.pdf_view.pageNavigator().back()

    def go_forward(self):
        self.pdf_view.pageNavigator().forward()

    def zoom_in(self):
        factor = min(MAX_ZOOM, max(MIN_ZOOM, self.pdf_view.zoomFactor() * ZOOM_STEP))
        self.set_custom_zoom(factor)

    def zoom_out(self):
        factor = max(MIN_ZOOM, min(MAX_ZOOM, self.pdf_view.zoomFactor() / ZOOM_STEP))
        self.set_custom_zoom(factor)

    def zoom_from_wheel(self, steps):
        """Apply bounded zoom steps from a Ctrl+mouse-wheel gesture."""
        if self.document.status() != QPdfDocument.Status.Ready or not steps:
            return
        steps = max(-8, min(8, int(steps)))
        factor = self.pdf_view.zoomFactor() * (ZOOM_STEP ** steps)
        self.set_custom_zoom(factor)

    def actual_size(self, _checked=False, *, persist=True):
        self.default_zoom = "100"
        self.set_custom_zoom(1.0)
        if persist:
            self.save_preferences({"default_zoom": self.default_zoom})

    def fit_width(self, _checked=False, *, persist=True):
        self.default_zoom = "fit_width"
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitToWidth)
        self.set_zoom_selector_text("Fit Width")
        if persist:
            self.save_preferences({"default_zoom": self.default_zoom})

    def fit_page(self, _checked=False, *, persist=True):
        self.default_zoom = "fit_page"
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.FitInView)
        self.set_zoom_selector_text("Fit Page")
        if persist:
            self.save_preferences({"default_zoom": self.default_zoom})

    def set_custom_zoom(self, factor):
        factor = max(MIN_ZOOM, min(MAX_ZOOM, factor))
        self.pdf_view.setZoomFactor(factor)
        self.pdf_view.setZoomMode(QPdfView.ZoomMode.Custom)
        self.set_zoom_selector_text(f"{round(factor * 100)}%")

    def zoom_text_changed(self, text):
        if self._zoom_selector_internal_change:
            return
        text = text.strip()
        if text == "Fit Width":
            self.fit_width()
        elif text == "Fit Page":
            self.fit_page()
        elif text.endswith("%"):
            try:
                value = float(text[:-1].strip()) / 100.0
            except ValueError:
                return
            self.set_custom_zoom(value)

    def zoom_editing_finished(self):
        self.zoom_text_changed(self.zoom_selector.currentText())

    def set_zoom_selector_text(self, text):
        self._zoom_selector_internal_change = True
        self.zoom_selector.setCurrentText(text)
        self._zoom_selector_internal_change = False

    def on_zoom_factor_changed(self, factor):
        self.zoom_status_label.setText(f"Zoom: {round(factor * 100)}%")
        if self.pdf_view.zoomMode() == QPdfView.ZoomMode.Custom:
            self.set_zoom_selector_text(f"{round(factor * 100)}%")

    # ---------- File operations ----------
    def rename_current_file(self):
        if not self.file_path:
            return
        old_path = self.file_path
        old_name = os.path.basename(old_path)
        new_name, accepted = QInputDialog.getText(
            self,
            app_dialog_title("Rename PDF File"),
            "New filename:",
            text=old_name,
        )
        if not accepted:
            return
        new_name = new_name.strip()
        if "\x00" in new_name:
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Rename PDF",
                "The filename contains an invalid character.",
            )
            return
        if not new_name:
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Rename PDF",
                "The filename cannot be empty.",
            )
            return
        if not new_name.lower().endswith(".pdf"):
            new_name += ".pdf"
        if os.path.basename(new_name) != new_name:
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Rename PDF",
                "Enter a filename, not a path.",
            )
            return
        new_path = os.path.join(os.path.dirname(old_path), new_name)
        if os.path.normcase(os.path.abspath(new_path)) == os.path.normcase(os.path.abspath(old_path)):
            return
        if os.path.lexists(new_path):
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Rename PDF",
                "A file with that name already exists.",
            )
            return
        self.document.close()
        try:
            rename_without_overwrite(old_path, new_path)
        except (OSError, ValueError) as exc:
            show_message(self, QMessageBox.Icon.Critical, "Rename Failed", str(exc))
            self.load_file(old_path)
            return
        self.file_path = None
        self.load_file(new_path)

    def open_externally(self):
        if not self.file_path:
            return
        if not open_with_host_application(self.file_path):
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Open Externally",
                "The operating system could not open this PDF.",
            )

    def delete_current_file(self):
        if not self.file_path:
            return
        old_path = self.file_path
        name = display_file_name(old_path)
        if not confirm_message(
            self,
            "Delete PDF",
            f"Permanently delete {name}?\n\nThis action cannot be undone by PortaPad.",
        ):
            return
        self.document.close()
        try:
            os.remove(old_path)
        except OSError as exc:
            show_message(self, QMessageBox.Icon.Critical, "Delete Failed", str(exc))
            self.load_file(old_path)
            return
        self.reset_document_state()

    def duplicate_current_file(self):
        if not self.file_path:
            return
        source = self.file_path
        directory = os.path.dirname(source)
        stem = Path(source).stem
        suggested = os.path.join(directory, f"{stem} copy.pdf")
        destination, _ = QFileDialog.getSaveFileName(
            self,
            app_dialog_title("Duplicate PDF"),
            suggested,
            "PDF Documents (*.pdf);;All Files (*)",
        )
        if not destination:
            return
        destination = os.path.abspath(os.path.expanduser(destination))
        if not destination.lower().endswith(".pdf"):
            destination += ".pdf"
        if os.path.normcase(destination) == os.path.normcase(os.path.abspath(source)):
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Duplicate PDF",
                "Choose a different filename for the duplicate.",
            )
            return
        try:
            copy_file_without_overwrite(source, destination)
        except FileExistsError:
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Duplicate PDF",
                "A file already exists at the selected destination.",
            )
        except OSError as exc:
            show_message(self, QMessageBox.Icon.Critical, "Duplicate Failed", str(exc))

    def open_containing_folder(self):
        if not self.file_path:
            return
        directory = os.path.dirname(self.file_path)
        if not open_with_host_application(directory):
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Open Containing Folder",
                "The operating system could not open the document folder.",
            )

    def open_external_url(self, url):
        if not open_url_with_host_application(url):
            show_message(
                self,
                QMessageBox.Icon.Warning,
                "Open Link",
                "The link could not be opened in the default browser.",
            )

    def open_github_repository(self):
        self.open_external_url(GITHUB_URL)

    def documentation_path(self):
        """Locate the bundled PDF, independently of the working directory."""
        documentation = Path(resource_path("docs", "Portapad-Documentation.pdf"))
        if documentation.is_file():
            return documentation
        appdir = os.environ.get("APPDIR", "").strip()
        if appdir:
            installed = Path(appdir) / "usr" / "share" / "doc" / APP_ID / "Portapad-Documentation.pdf"
            if installed.is_file():
                return installed
        return None

    def open_documentation(self):
        """Display the bundled documentation PDF in an independent Portapad window."""
        documentation = self.documentation_path()
        if documentation is None:
            show_message(
                self,
                QMessageBox.Icon.Information,
                "Documentation",
                "The bundled PortaPad documentation PDF could not be found.",
            )
            return False
        # Reuse the existing New Window path and its ordinary PDF safeguards;
        # the originating window and its document are never replaced.
        window = self.new_window(str(documentation))
        if window.file_path != os.path.abspath(str(documentation)):
            window.close()
            return False
        return True

    def report_an_issue(self):
        self.open_external_url(ISSUES_URL)

    def show_document_properties(self):
        if not self.file_path or self.document.status() != QPdfDocument.Status.Ready:
            return
        # MaqaronyPad 1.2.10's two-group read-only Properties presentation.
        dialog = QDialog(self)
        dialog.setWindowTitle(app_dialog_title("Properties"))
        dialog.setWindowIcon(self.windowIcon())
        dialog.setMinimumWidth(640)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(12)

        def add_group(title, rows):
            box = QGroupBox(title, dialog)
            form = QFormLayout(box)
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
            for label, value in rows:
                # Preserve Portapad's bounded, non-HTML metadata display.
                text = bounded_plain_text(value).replace("\r", " ").replace("\n", " ")
                field = QLineEdit(text if text else "—", box)
                field.setReadOnly(True)
                field.setCursorPosition(0)
                form.addRow(label, field)
            layout.addWidget(box)

        path = Path(self.file_path)
        try:
            stat_result = path.stat()
            size = f"{stat_result.st_size:,} bytes"
            modified = datetime.fromtimestamp(stat_result.st_mtime).astimezone().strftime(
                "%Y-%m-%d %H:%M:%S %Z"
            )
            permissions = oct(stat_result.st_mode & 0o777)
        except OSError:
            size = modified = permissions = "Unavailable"

        add_group("File", (
            ("Name", path.name),
            ("Location", str(path.parent)),
            ("Full path", str(path)),
            ("Size", size),
            ("Modified", modified),
            ("Permissions", permissions),
        ))
        add_group("Document", (
            ("Pages", f"{self.document.pageCount():,}"),
            ("Title", self.document.metaData(QPdfDocument.MetaDataField.Title)),
            ("Author", self.document.metaData(QPdfDocument.MetaDataField.Author)),
            ("Subject", self.document.metaData(QPdfDocument.MetaDataField.Subject)),
            ("Creator", self.document.metaData(QPdfDocument.MetaDataField.Creator)),
            ("Producer", self.document.metaData(QPdfDocument.MetaDataField.Producer)),
        ))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, parent=dialog)
        buttons.accepted.connect(dialog.accept)
        layout.addWidget(buttons)
        dialog.exec()

    # ---------- Printing ----------
    def print_document(self):
        if self.document.status() != QPdfDocument.Status.Ready or self.document.pageCount() <= 0:
            return
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setFromTo(1, self.document.pageCount())
        dialog = QPrintDialog(printer, self)
        dialog.setWindowTitle(app_dialog_title("Print"))
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        final_output = printer.outputFileName().strip()
        temporary_output = None
        if final_output:
            final_output = os.path.abspath(os.path.expanduser(final_output))
            suffix = Path(final_output).suffix or ".pdf"
            try:
                temporary_output = create_atomic_output_temp(
                    final_output, prefix=".portapad-print-", suffix=f".tmp{suffix}"
                )
                printer.setOutputFileName(temporary_output)
            except OSError as exc:
                show_message(
                    self,
                    QMessageBox.Icon.Critical,
                    "Print Failed",
                    f"Could not prepare a safe print output file:\n{exc}",
                )
                return

        completed = self.render_pdf_to_printer(printer)
        if not temporary_output:
            return
        if not completed:
            try:
                os.remove(temporary_output)
            except OSError:
                pass
            return
        try:
            install_atomic_output(temporary_output, final_output)
        except OSError as exc:
            try:
                os.remove(temporary_output)
            except OSError:
                pass
            show_message(
                self,
                QMessageBox.Icon.Critical,
                "Print Failed",
                f"The print job completed but the output could not be installed:\n{exc}",
            )

    def print_page_sequence(self, printer):
        """Resolve the print dialog's page-range and page-order choices explicitly."""
        page_count = self.document.pageCount()
        print_range = printer.printRange()
        if print_range == QPrinter.PrintRange.CurrentPage:
            current = self.pdf_view.pageNavigator().currentPage()
            pages = [max(0, min(current, page_count - 1))]
        elif print_range == QPrinter.PrintRange.PageRange:
            first = max(1, min(printer.fromPage() or 1, page_count))
            last = max(first, min(printer.toPage() or page_count, page_count))
            pages = list(range(first - 1, last))
        else:
            pages = list(range(page_count))

        if printer.pageOrder() == QPrinter.PageOrder.LastPageFirst:
            pages.reverse()
        return pages

    def render_pdf_to_printer(self, printer):
        pages = self.print_page_sequence(printer)
        painter = QPainter()
        completed = False
        error_message = None

        try:
            if not pages:
                raise RuntimeError("The selected print range contains no pages.")
            if not painter.begin(printer):
                raise RuntimeError("Could not initialise the printer.")

            resolution = max(1, printer.resolution())
            for output_index, page_number in enumerate(pages):
                if output_index > 0 and not printer.newPage():
                    raise RuntimeError("The printer could not start a new page.")

                paint_rect = printer.pageLayout().paintRectPixels(resolution)
                page_size = self.document.pagePointSize(page_number)
                dimensions = (
                    paint_rect.width(), paint_rect.height(),
                    page_size.width(), page_size.height(),
                )
                if (
                    any(not math.isfinite(float(value)) for value in dimensions)
                    or paint_rect.width() <= 0
                    or paint_rect.height() <= 0
                    or page_size.width() <= 0
                    or page_size.height() <= 0
                ):
                    raise RuntimeError(
                        f"Page {page_number + 1} has invalid print dimensions."
                    )

                scale = min(
                    paint_rect.width() / page_size.width(),
                    paint_rect.height() / page_size.height(),
                )
                target_width = page_size.width() * scale
                target_height = page_size.height() * scale
                render_width = max(1, int(round(target_width)))
                render_height = max(1, int(round(target_height)))

                largest_dimension = max(render_width, render_height)
                if largest_dimension > MAX_PRINT_RENDER_DIMENSION:
                    reduction = MAX_PRINT_RENDER_DIMENSION / largest_dimension
                    render_width = max(1, int(round(render_width * reduction)))
                    render_height = max(1, int(round(render_height * reduction)))

                image = self.document.render(
                    page_number, QSize(render_width, render_height)
                )
                if image.isNull():
                    raise RuntimeError(f"Page {page_number + 1} could not be rendered.")

                x = paint_rect.x() + (paint_rect.width() - target_width) / 2
                y = paint_rect.y() + (paint_rect.height() - target_height) / 2
                painter.drawImage(QRectF(x, y, target_width, target_height), image)

            completed = True
        except Exception as exc:
            error_message = str(exc) or "The print job could not be completed."
        finally:
            if painter.isActive():
                painter.end()

        if not completed:
            show_message(
                self, QMessageBox.Icon.Critical, "Print Failed", error_message
            )
        return completed

    # ---------- Dialogs and status ----------
    def show_keyboard_shortcuts_dialog(self):
        if self.shortcuts_dialog is not None:
            dialog = self.shortcuts_dialog
            dialog.show()
            dialog.raise_()
            dialog.activateWindow()
            dialog.search.setFocus(Qt.FocusReason.ShortcutFocusReason)
            return

        groups = [
            ("File", [
                ("Open PDF", self.open_action),
                ("Close Document", self.close_document_action),
                ("Join PDFs", self.join_pdfs_action),
                ("Duplicate File", self.duplicate_action),
                ("Rename", self.rename_action),
                ("Delete File", self.delete_action),
                ("Open Externally", self.external_action),
                ("Open Containing Folder", self.folder_action),
                ("Properties", self.properties_action),
                ("Print", self.print_action),
                ("New Window", self.new_window_action),
                ("Exit", self.exit_action),
            ]),
            ("Navigate", [
                ("Previous Page", QKeySequence("Left")),
                ("Next Page", QKeySequence("Right")),
                ("Back", self.back_action),
                ("Forward", self.forward_action),
                ("Go To Page", QKeySequence("G")),
            ]),
            ("View", [
                ("Contents", QKeySequence("C")),
                ("Zoom In", self.zoom_in_action),
                ("Zoom Out", self.zoom_out_action),
                ("Actual Size", self.actual_size_action),
                ("Fit Width", QKeySequence("W")),
                ("Fit Page", QKeySequence("P")),
            ]),
            ("Help", [
                ("Documentation", self.documentation_action),
                ("Keyboard Shortcuts", self.keyboard_shortcuts_action),
            ]),
        ]
        dialog = KeyboardShortcutsDialog(groups, self)
        dialog.finished.connect(lambda _result: setattr(self, "shortcuts_dialog", None))
        self.shortcuts_dialog = dialog
        dialog.show()
        dialog.search.setFocus(Qt.FocusReason.ShortcutFocusReason)

    def update_about_attribution_colours(self):
        if self.about_details_label is None:
            return
        selected = self.effective_shell_theme()
        colour = ("#7777ff" if selected == "dark" else "#0000ff") if self.retro_theme else ("#9cdcfe" if selected == "dark" else "#0b64a0")
        self.about_details_label.setText(
            self.about_details_html.replace("<a href=", f"<a style='color:{colour}' href=")
        )

    def show_about_dialog(self):
        if self.about_dialog is not None:
            self.about_dialog.show()
            self.about_dialog.raise_()
            self.about_dialog.activateWindow()
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(app_dialog_title("About"))
        dialog.setWindowIcon(self.windowIcon())
        dialog.setModal(False)
        dialog.setMinimumWidth(390)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(24, 22, 24, 18)
        layout.setSpacing(10)

        pixmap = self.windowIcon().pixmap(112, 112)
        if pixmap.isNull():
            icon_asset = resource_path("icons", "portapad.png")
            if not os.path.isfile(icon_asset):
                icon_asset = resource_path("icons", "portapad.svg")
            pixmap = QPixmap(icon_asset)
        if not pixmap.isNull():
            logo = QLabel(dialog)
            logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
            logo.setPixmap(
                pixmap.scaled(
                    112,
                    112,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            layout.addWidget(logo)

        application_name = QLabel(f"<h2>{APP_NAME}</h2>", dialog)
        application_name.setTextFormat(Qt.TextFormat.RichText)
        application_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(application_name)

        version = QLabel(f"Version {APP_VERSION}", dialog)
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(version)

        tagline = QLabel("<b>Friendly. Fast. Focused.</b>", dialog)
        tagline.setTextFormat(Qt.TextFormat.RichText)
        tagline.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(tagline)

        description = QLabel(
            "A lightweight desktop PDF reader with focused Single Page reading, "
            "native PDF Contents, printing, PDF joining, and practical file actions.",
            dialog,
        )
        description.setWordWrap(True)
        description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(description)

        preferences_path = html.escape(str(self.config_file))
        details = QLabel(
            f"<a href='{GITHUB_URL}'>{GITHUB_URL}</a><br>"
            "Built with Python, PyQt6, Qt PDF, and the Nuxpad 2 interface framework.<br>"
            f"<b>Configuration:</b> {preferences_path}<br><br>"
            "Copyright © 2026 Bruno Machado ("
            "<a href='https://github.com/brunonlinespace/'>brunonlinespace</a>)<br>"
            "Licensed under the GNU General Public License v3 or later.<br>"
            "Retro appearance: "
            "<a href='https://github.com/grassmunk/chicago95'>Chicago95</a> / "
            "<a href='https://github.com/thesquash/gtk-theme-raleigh'>Gtk-Theme-Raleigh</a>.",
            dialog,
        )
        details.setTextFormat(Qt.TextFormat.RichText)
        details.setAlignment(Qt.AlignmentFlag.AlignCenter)
        details.setOpenExternalLinks(False)
        details.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        details.linkActivated.connect(self.open_external_url)
        self.about_details_label = details
        self.about_details_html = details.text()
        self.update_about_attribution_colours()
        layout.addWidget(details)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok, parent=dialog)
        ok_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        if ok_button is not None:
            ok_button.setText("OK")
        buttons.accepted.connect(dialog.close)
        layout.addWidget(buttons)
        dialog.finished.connect(lambda _result: (setattr(self, "about_dialog", None), setattr(self, "about_details_label", None)))
        self.about_dialog = dialog
        dialog.show()

    def update_title(self):
        name = display_file_name(self.file_path) if self.file_path else "No document"
        self.setWindowTitle(f"{name} — {APP_NAME}")

    def update_document_controls(self):
        ready = self.document.status() == QPdfDocument.Status.Ready
        count = self.document.pageCount() if ready else 0
        current = self.pdf_view.pageNavigator().currentPage() if ready else 0
        has_path = bool(self.file_path)
        has_pending = bool(self.pending_file_path)

        self.previous_page_button.setEnabled(ready and current > 0)
        self.next_page_button.setEnabled(ready and current < count - 1)
        self.page_selector.setEnabled(ready and count > 0)
        self.zoom_out_button.setEnabled(ready)
        self.zoom_in_button.setEnabled(ready)
        self.zoom_selector.setEnabled(ready)

        self.close_document_action.setEnabled(ready or has_path or has_pending)
        self.properties_action.setEnabled(ready and has_path)
        self.print_action.setEnabled(ready and count > 0)
        self.more_actions_menu.setEnabled(has_path)
        self.join_pdfs_action.setEnabled(not PDF_JOIN_DISABLED)

        if not ready:
            self.page_status_label.setText("Page: 0 / 0")
            self.zoom_status_label.setText("Zoom: 100%")

    # ---------- Drag and drop ----------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and any(url.isLocalFile() for url in event.mimeData().urls()):
            event.acceptProposedAction()
        else:
            super().dragEnterEvent(event)

    def dropEvent(self, event):
        paths = [url.toLocalFile() for url in event.mimeData().urls() if url.isLocalFile()]
        files = [path for path in paths if os.path.isfile(path)]
        if files:
            self.open_dropped_files(files, modifiers=event.modifiers())
            event.acceptProposedAction()
        else:
            super().dropEvent(event)

    def open_dropped_files(self, files, *, modifiers=Qt.KeyboardModifier.NoModifier):
        pdfs = [os.path.abspath(path) for path in files if path.lower().endswith(".pdf")]
        ignored = len(files) - len(pdfs)

        control_pressed = bool(modifiers & Qt.KeyboardModifier.ControlModifier)
        shift_pressed = bool(modifiers & Qt.KeyboardModifier.ShiftModifier)
        if control_pressed:
            # Ctrl has absolute precedence over the saved App Drag and Drop mode:
            # the drop is routed to the same Join PDFs organiser as Ctrl+J.
            effective_mode = "join_pdfs"
        elif shift_pressed:
            # Shift momentarily inverts the user's normal open destination.
            effective_mode = (
                "new_window" if self.drop_open_mode == "active_window" else "active_window"
            )
        else:
            effective_mode = self.drop_open_mode
        drop_limit = MAX_MERGE_FILES if effective_mode == "join_pdfs" else MAX_BATCH_OPEN_FILES
        overflow = 0
        join_paths = None
        if effective_mode == "join_pdfs":
            # Drag-to-join is an extension of the active document: put the PDF
            # already open in this window first, then append the dropped PDFs in
            # drop order. De-duplicate paths so dropping the active PDF itself does
            # not add it twice. The combined organiser still obeys MAX_MERGE_FILES.
            join_paths = []
            seen = set()

            def append_join_path(path):
                absolute = os.path.abspath(os.path.expanduser(os.fspath(path)))
                key = os.path.normcase(os.path.realpath(absolute))
                if key not in seen:
                    seen.add(key)
                    join_paths.append(absolute)

            if self.file_path and self.file_path.lower().endswith(".pdf") and os.path.isfile(self.file_path):
                append_join_path(self.file_path)
            for path in pdfs:
                append_join_path(path)
            overflow = max(0, len(join_paths) - drop_limit)
            if overflow:
                join_paths = join_paths[:drop_limit]
        else:
            overflow = max(0, len(pdfs) - drop_limit)
            if overflow:
                pdfs = pdfs[:drop_limit]

        if not pdfs:
            show_message(
                self,
                QMessageBox.Icon.Information,
                "No PDFs Found",
                f"{APP_NAME} {APP_VERSION} opens PDF files only.",
            )
            return

        if effective_mode == "join_pdfs":
            self.show_join_pdfs_dialog(initial_paths=join_paths, preload_current=False)
        elif effective_mode == "active_window":
            self.load_file(pdfs[0])
            for path in pdfs[1:]:
                self.new_window(path)
        else:
            for path in pdfs:
                self.new_window(path)

        if ignored or overflow:
            details = []
            if ignored:
                details.append(
                    f"{ignored} non-PDF file{' was' if ignored == 1 else 's were'} ignored."
                )
            if overflow:
                disposition = "added to Join PDFs" if effective_mode == "join_pdfs" else "opened"
                details.append(
                    f"{overflow} additional PDF file{' was' if overflow == 1 else 's were'} "
                    f"not {disposition} because one drop is limited to {drop_limit} PDFs."
                )
            show_message(
                self,
                QMessageBox.Icon.Information,
                "Files Ignored",
                "\n\n".join(details),
            )

    def closeEvent(self, event):
        self._is_closing = True
        self._shell_theme_timer.stop()
        if self.shortcuts_dialog is not None:
            self.shortcuts_dialog.close()
        if self.about_dialog is not None:
            self.about_dialog.close()
        self.document.close()
        if not any(window is not self and not getattr(window, "_is_closing", False)
                   for window in tuple(OPEN_WINDOWS)):
            uninstall_dialog_theme_filter()
        event.accept()


def show_missing_pdf_module_error():
    message = (
        f"{APP_NAME} requires the PyQt6 Qt PDF modules.\n\n"
        f"Install or update PyQt6 in the same Python environment used to run {APP_NAME}:\n\n"
        "python -m pip install --upgrade PyQt6\n\n"
        f"Import error: {PDF_IMPORT_ERROR}"
    )
    show_message(
        None,
        QMessageBox.Icon.Critical,
        "Cannot Start",
        message,
    )


def main():
    global PDF_JOIN_DISABLED
    arguments = sys.argv[1:]
    if "--version" in arguments:
        print(f"{APP_NAME} {APP_VERSION}")
        return 0
    if "--portapad-pdf-join-self-test" in arguments:
        if not PDF_JOIN_MODULE_AVAILABLE or pdf_join_self_test_pypdf is None:
            print(f"PDF join self-test failed: {PDF_JOIN_IMPORT_ERROR}", file=sys.stderr)
            return 1
        try:
            result = pdf_join_self_test_pypdf()
            print(f"PDF join self-test passed with pypdf {result['pypdf']} ({result['pages']} pages; annotation compatibility PASS).")
            return 0
        except Exception:
            traceback.print_exc()
            return 1

    PDF_JOIN_DISABLED = "--disable-pdf-join" in arguments
    gui_smoke_test = "--portapad-smoke-test" in arguments
    configure_platform_identity()
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_DontShowIconsInMenus, True)
    application = QApplication([sys.argv[0]] if gui_smoke_test else sys.argv)
    sys.excepthook = qt_exception_hook
    application.setApplicationName(APP_NAME)
    application.setApplicationVersion(APP_VERSION)
    application.setOrganizationName(ORGANIZATION_NAME)
    application.setOrganizationDomain(ORGANIZATION_NAME)
    if hasattr(application, "setDesktopFileName"):
        application.setDesktopFileName(DESKTOP_ID)
    application.setQuitOnLastWindowClosed(True)

    if not PDF_MODULE_AVAILABLE:
        show_missing_pdf_module_error()
        return 1

    if gui_smoke_test:
        try:
            window = Portapad()
            window.show()
            for _ in range(3):
                application.processEvents()
            if not window.isVisible():
                raise RuntimeError("PortaPad main window did not become visible")
            if window.document is None or window.pdf_view is None:
                raise RuntimeError("PortaPad PDF widgets did not initialize")
            if window.pdf_view.pageMode() != QPdfView.PageMode.SinglePage:
                raise RuntimeError("Portapad 1.1.5 must start in Qt SinglePage mode")
            window.show_contents = True
            window.apply_contents_visibility(persist=False)
            application.processEvents()
            if not window.contents_panel.isVisible() or not window.contents_button.isChecked():
                raise RuntimeError("Contents surfaces did not show the Contents pane")
            window.show_contents = False
            window.apply_contents_visibility(persist=False)
            application.processEvents()
            if window.contents_panel.isVisible() or window.contents_button.isChecked():
                raise RuntimeError("Contents surfaces did not hide the Contents pane")
            if window.pdf_view.pageMode() != QPdfView.PageMode.SinglePage:
                raise RuntimeError("Contents toggle changed the Single Page reader mode")
            window.close()
            application.processEvents()
            print("GUI smoke test passed.")
            return 0
        except Exception:
            traceback.print_exc()
            return 1

    initial_files = [arg for arg in arguments if not arg.startswith("--")]
    overflow = max(0, len(initial_files) - MAX_BATCH_OPEN_FILES)
    initial_files = initial_files[:MAX_BATCH_OPEN_FILES]
    first_file = initial_files[0] if initial_files else None
    window = Portapad(first_file)
    window.show()
    for file_path in initial_files[1:]:
        window.new_window(file_path)
    if overflow:
        show_message(
            window,
            QMessageBox.Icon.Information,
            "Files Not Opened",
            f"{overflow} additional command-line file{' was' if overflow == 1 else 's were'} "
            f"not opened because one launch is limited to {MAX_BATCH_OPEN_FILES} PDFs.",
        )
    try:
        return application.exec()
    finally:
        uninstall_dialog_theme_filter()


if __name__ == "__main__":
    raise SystemExit(main())
