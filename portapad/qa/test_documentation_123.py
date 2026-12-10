#!/usr/bin/env python3
"""Portapad 1.2.3 Documentation routing contract, independent of Qt availability."""
from __future__ import annotations

import ast
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SOURCE = (ROOT / "portapad" / "portapad.py").read_text(encoding="utf-8")
DOCUMENT = ROOT / "portapad" / "docs" / "Portapad-Documentation.pdf"


def method():
    module = ast.parse(SOURCE)
    cls = next(node for node in module.body if isinstance(node, ast.ClassDef) and node.name == "Portapad")
    return next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == "open_documentation")


def isolated_method():
    node = method()
    wrapper = ast.Module(body=[node], type_ignores=[])
    ast.fix_missing_locations(wrapper)
    # The source method body itself is executed, not a copied implementation.
    namespace = {
        "Path": Path,
        "os": os,
        "QMessageBox": type("QMessageBox", (), {"Icon": type("Icon", (), {"Information": object()})}),
        "show_message": lambda *args: messages.append(args),
        "resource_path": lambda *parts: str(DOCUMENT),
    }
    exec(compile(wrapper, "portapad.py", "exec"), namespace)
    return namespace["open_documentation"], namespace


messages = []


class FakeWindow:
    def documentation_path(self):
        return DOCUMENT

    def __init__(self):
        self.file_path = "existing-active-document.pdf"
        self.opened = []
        self.spawned = None

    def new_window(self, path):
        self.opened.append(path)
        class Other:
            file_path = os.path.abspath(path)
            closed = False
            def close(self): self.closed = True
        self.spawned = Other()
        return self.spawned


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        messages.clear()

    def test_asset_is_valid_approved_print_document(self):
        with DOCUMENT.open("rb") as handle:
            self.assertEqual(handle.read(5), b"%PDF-")
        self.assertGreater(DOCUMENT.stat().st_size, 4096)
        try:
            import fitz
        except ImportError:
            return
        with fitz.open(str(DOCUMENT)) as doc:
            self.assertEqual(len(doc), 9)
            text = "\n".join(page.get_text() for page in doc)
        self.assertIn("PortaPad", text)
        self.assertIn("1.2.5", text)
        self.assertIn("Join PDFs", text)
        self.assertIn("Keyboard Shortcuts", text)
        self.assertIn("GNU General Public License", text)
        self.assertIn("Repository: https://github.com/pythoine/portapad", text)
        self.assertIn("What PortaPad is", text)
        self.assertIn("About PortaPad", text)
        self.assertIn("Suite Pythoine: https://github.com/pythoine/suite", text)
        self.assertIn("Publisher: https://github.com/brunonlinespace/", text)
        self.assertNotIn("https://github.com/brunonlinespace/portapad", text)
        self.assertNotIn("Portapad is", text)
        if 'fitz' in sys.modules:
            with fitz.open(str(DOCUMENT)) as doc:
                links = [link.get('uri') for page in doc for link in page.get_links() if link.get('uri')]
            self.assertNotIn("https://github.com/brunonlinespace/portapad", links)
            self.assertIn("https://github.com/pythoine/portapad", links)
            self.assertIn("https://github.com/pythoine/suite", links)

    def test_asset_lookup_source_and_appdir_fallback(self):
        classnode = next(x for x in ast.parse(SOURCE).body
                         if isinstance(x, ast.ClassDef) and x.name == "Portapad")
        lookup = next(x for x in classnode.body
                      if isinstance(x, ast.FunctionDef) and x.name == "documentation_path")
        wrapper = ast.Module(body=[lookup], type_ignores=[])
        ast.fix_missing_locations(wrapper)
        ns = {"Path": Path, "os": os, "APP_ID": "portapad",
              "resource_path": lambda *parts: str(DOCUMENT)}
        exec(compile(wrapper, "portapad.py", "exec"), ns)
        self.assertEqual(ns["documentation_path"](object()), DOCUMENT)

    def test_new_window_only_existing_pdf_untouched(self):
        fn, _ = isolated_method()
        fake = FakeWindow()
        self.assertTrue(fn(fake))
        self.assertEqual(fake.opened, [str(DOCUMENT)])
        self.assertEqual(fake.file_path, "existing-active-document.pdf")
        self.assertEqual(fake.spawned.file_path, str(DOCUMENT))
        self.assertFalse(messages)

    def test_missing_asset_does_not_create_new_window(self):
        fn, _ = isolated_method()
        fake = FakeWindow()
        fake.documentation_path = lambda: None
        self.assertFalse(fn(fake))
        self.assertFalse(fake.opened)
        self.assertEqual(len(messages),1)

    def test_failed_load_closes_empty_window(self):
        fn, _ = isolated_method()
        class Failed(FakeWindow):
            def new_window(self, path):
                result = super().new_window(path)
                result.file_path = None
                return result
        fake = Failed()
        self.assertFalse(fn(fake))
        self.assertTrue(fake.spawned.closed)
        self.assertEqual(fake.file_path,"existing-active-document.pdf")

    @unittest.skipUnless(__import__("importlib").util.find_spec("PyQt6") is not None, "PyQt6 is not installed")
    def test_live_qt_new_window_integration(self):
        # This is intentionally a real Qt invocation when the host supplies QtPdf.
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        import importlib.util
        import sys
        sys.path.insert(0,str(ROOT / "portapad"))
        from PyQt6.QtWidgets import QApplication
        from PyQt6.QtPdf import QPdfDocument
        spec = importlib.util.spec_from_file_location("portapad_runtime_123", ROOT / "portapad" / "portapad.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        application = QApplication.instance() or QApplication(["portapad-doc-qa"])
        active = module.Portapad()
        try:
            self.assertIsNone(active.file_path)
            self.assertTrue(active.open_documentation())
            others = [w for w in module.OPEN_WINDOWS if w is not active and not w._is_closing]
            self.assertEqual(len(others), 1)
            self.assertEqual(Path(others[0].file_path).resolve(), DOCUMENT.resolve())
            self.assertIsNone(active.file_path)
            self.assertGreaterEqual(others[0].document.pageCount(), 1)
        finally:
            for w in list(module.OPEN_WINDOWS):
                w.close()
            application.processEvents()


if __name__ == "__main__":
    unittest.main()
