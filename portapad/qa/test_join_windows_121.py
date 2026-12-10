"""1.2.1 join install regression: Windows sharing retries and Linux atomic parity.

Runs without PyQt6 or pypdf. Native Qt finalisation is guarded separately by
release_check and must additionally be exercised on a real Windows host.
"""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "pdf_join.py"
spec = importlib.util.spec_from_file_location("portapad_join_121", MODULE_PATH)
join = importlib.util.module_from_spec(spec)
spec.loader.exec_module(join)


def locked(code: int) -> PermissionError:
    error = PermissionError(13, "sharing violation")
    error.winerror = code
    return error


class JoinInstallation121(unittest.TestCase):
    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory(prefix="portapad-121-install-")
        self.addCleanup(self.temp_directory.cleanup)
        self.base = Path(self.temp_directory.name)
        self.temporary = self.base / ".portapad-join-test.tmp.pdf"
        self.destination = self.base / "result.pdf"
        self.temporary.write_bytes(b"%PDF-1.4\njoined content")
        self.destination.write_bytes(b"original target bytes")

    def test_linux_single_atomic_attempt_and_existing_mode(self):
        original_replace = os.replace
        with patch.object(join, "_windows_join_sharing_error", return_value=False), \
             patch.object(join.os, "replace", wraps=original_replace) as replace, \
             patch.object(join.time, "sleep") as sleep:
            join.install_joined_output(str(self.temporary), str(self.destination))
        replace.assert_called_once()
        sleep.assert_not_called()
        self.assertFalse(self.temporary.exists())
        self.assertEqual(self.destination.read_bytes(), b"%PDF-1.4\njoined content")

    def test_windows_sharing_32_and_33_retry_then_replace(self):
        original_replace = os.replace
        for winerror in (32, 33):
            with self.subTest(winerror=winerror):
                self.temporary.write_bytes(b"%PDF-1.4\njoined content")
                self.destination.write_bytes(b"original target bytes")
                attempts = []

                def replace_side_effect(source, target):
                    attempts.append((source, target))
                    if len(attempts) < 3:
                        raise locked(winerror)
                    return original_replace(source, target)

                with patch.object(join, "_windows_join_sharing_error",
                                  side_effect=lambda e: getattr(e, "winerror", None) in (32, 33)), \
                     patch.object(join.os, "replace", side_effect=replace_side_effect), \
                     patch.object(join.time, "sleep") as sleep:
                    join.install_joined_output(str(self.temporary), str(self.destination))
                self.assertEqual(len(attempts), 3)
                self.assertEqual([call.args[0] for call in sleep.call_args_list], [0.10, 0.20])
                self.assertFalse(self.temporary.exists())
                self.assertEqual(self.destination.read_bytes(), b"%PDF-1.4\njoined content")

    def test_exhausted_windows_lock_keeps_original_and_verified_temporary(self):
        with patch.object(join, "_windows_join_sharing_error", return_value=True), \
             patch.object(join.os, "replace", side_effect=locked(32)) as replace, \
             patch.object(join.time, "sleep") as sleep:
            with self.assertRaisesRegex(join.PdfJoinInstallError, "sharing/lock violation"):
                join.install_joined_output(str(self.temporary), str(self.destination))
        self.assertEqual(replace.call_count, 4)
        self.assertEqual([call.args[0] for call in sleep.call_args_list], [0.10, 0.20, 0.30])
        self.assertEqual(self.destination.read_bytes(), b"original target bytes")
        self.assertEqual(self.temporary.read_bytes(), b"%PDF-1.4\njoined content")

    def test_nonsharing_errors_do_not_retry(self):
        with patch.object(join, "_windows_join_sharing_error", return_value=False), \
             patch.object(join.os, "replace", side_effect=PermissionError(13, "denied")) as replace, \
             patch.object(join.time, "sleep") as sleep:
            with self.assertRaisesRegex(join.PdfJoinInstallError, "denied"):
                join.install_joined_output(str(self.temporary), str(self.destination))
        replace.assert_called_once()
        sleep.assert_not_called()
        self.assertTrue(self.temporary.exists())
        self.assertEqual(self.destination.read_bytes(), b"original target bytes")

    def test_windows_error_classifier_is_strict(self):
        # No simulated system-wide os.name changes: verify real host selection
        # and each WinError code separately.
        for error_code in (32, 33, 5, 2):
            error = locked(error_code)
            expected = (os.name == "nt" and error_code in (32, 33))
            self.assertEqual(join._windows_join_sharing_error(error), expected)
        self.assertFalse(join._windows_join_sharing_error(OSError(5, "unknown")))


if __name__ == "__main__":
    unittest.main(verbosity=2)
