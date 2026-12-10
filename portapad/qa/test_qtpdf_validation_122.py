#!/usr/bin/env python3
"""1.2.2 regression: Add PDFs uses QPdfDocument(None), not QPdfDocument().

The pure-Python contract checks run without PyQt6 and reproduce the exact
constructor error that slipped through 1.2.1. With PyQt6 QtPdf installed, a
real Qt integration test validates the Add PDFs dialog using a valid PDF.
"""
from __future__ import annotations

import ast
import os
from pathlib import Path
import sys
import tempfile
import textwrap
import unittest
from unittest.mock import Mock

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'portapad.py'


def method_source():
    module = ast.parse(SOURCE.read_text(encoding='utf-8'))
    klass = next(n for n in module.body if isinstance(n, ast.ClassDef) and n.name == 'JoinPdfsDialog')
    method = next(n for n in klass.body if isinstance(n, ast.FunctionDef) and n.name == '_qt_page_count')
    return method


class _Signal:
    def connect(self, callback):
        self.callback = callback


class _Timer:
    def __init__(self):
        self.timeout = _Signal()
    def setSingleShot(self, value):
        assert value is True
    def start(self, msec):
        raise AssertionError('Ready document should not start an event-loop timer')
    def stop(self):
        pass


class _Loop:
    def isRunning(self):
        return False
    def quit(self):
        pass
    def exec(self):
        raise AssertionError('Ready document should not enter the event loop')


class _PdfDocument:
    """Fake mimics the actual PyQt constructor requiring a parent argument."""
    instances = []
    class Status:
        Ready = 1
        Error = 2
    class Error:
        IncorrectPassword = 3
    def __init__(self, parent):
        if parent is not None:
            raise AssertionError('Verification PDF must have no persistent Qt parent')
        self.parent = parent
        self.statusChanged = _Signal()
        self.closed = False
        self.destroyed = False
        self.instances.append(self)
    def load(self, path):
        if path == 'raise-load':
            raise RuntimeError('simulated load failure')
        return None
    def status(self):
        return self.Status.Ready
    def pageCount(self):
        return 2
    def close(self):
        self.closed = True


class _Sip:
    @staticmethod
    def delete(document):
        if not document.closed:
            raise AssertionError('QPdfDocument must close before destruction')
        document.destroyed = True


class QtPdfConstructorContract(unittest.TestCase):
    def setUp(self):
        self.method = method_source()
        self.pdf = _PdfDocument
        self.pdf.instances.clear()
        # Execute the real, unmodified method body with strict Qt test doubles.
        harness = ast.ClassDef(name='_Harness', bases=[], keywords=[],
                               body=[self.method], decorator_list=[])
        ast.fix_missing_locations(harness)
        namespace = dict(QPdfDocument=self.pdf, QEventLoop=_Loop,
                         QTimer=_Timer, sip=_Sip)
        exec(compile(ast.Module(body=[harness], type_ignores=[]), str(SOURCE), 'exec'), namespace)
        self.harness = namespace['_Harness']()

    def test_explicit_null_parent_and_destroyed_after_page_count(self):
        self.assertEqual(self.harness._qt_page_count('sample.pdf'), 2)
        self.assertEqual(len(self.pdf.instances), 1)
        document = self.pdf.instances[0]
        self.assertIsNone(document.parent)
        self.assertTrue(document.closed)
        self.assertTrue(document.destroyed)

    def test_exception_still_closes_and_destroys(self):
        with self.assertRaisesRegex(RuntimeError, 'simulated load failure'):
            self.harness._qt_page_count('raise-load')
        self.assertEqual(len(self.pdf.instances), 1)
        self.assertTrue(self.pdf.instances[0].closed)
        self.assertTrue(self.pdf.instances[0].destroyed)


def make_valid_test_pdf(path: Path):
    """Generate a minimal, correctly cross-referenced one-page PDF, no pypdf needed."""
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << >> /Contents 4 0 R >>',
        b'<< /Length 0 >>\nstream\n\nendstream',
    ]
    output = bytearray(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = [0]
    for index, contents in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f'{index} 0 obj\n'.encode('ascii'))
        output.extend(contents)
        output.extend(b'\nendobj\n')
    xref_start = len(output)
    output.extend(f'xref\n0 {len(offsets)}\n'.encode('ascii'))
    output.extend(b'0000000000 65535 f \n')
    for position in offsets[1:]:
        output.extend(f'{position:010d} 00000 n \n'.encode('ascii'))
    output.extend(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n'.encode('ascii'))
    path.write_bytes(output)


class QtPdfRealIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
        try:
            from PyQt6.QtWidgets import QApplication, QWidget
            from PyQt6.QtPdf import QPdfDocument
        except ImportError as error:
            raise unittest.SkipTest(f'PyQt6.QtPdf unavailable: {error} (run on Qt-equipped Windows/Fedora)')
        cls.QApplication = QApplication
        cls.QWidget = QWidget
        cls.app = QApplication.instance() or QApplication([])
        sys.path.insert(0, str(ROOT))
        import portapad
        cls.module = portapad

    def test_actual_add_pdfs_dialog_verifies_pdf_without_constructor_error(self):
        with tempfile.TemporaryDirectory(prefix='portapad-qtpdf-122-') as dirname:
            path = Path(dirname) / 'minimal.pdf'
            make_valid_test_pdf(path)
            owner = self.QWidget()
            owner.file_path = ''
            owner.inspect_pdf_file = lambda path: (True, '')
            backend = {'kind': 'pypdf', 'label': 'Qt test backend', 'note': None}
            dialog = self.module.JoinPdfsDialog(owner, backend, initial_paths=[], preload_current=False)
            try:
                self.assertEqual(dialog._qt_page_count(str(path)), 1)
                # Real production Add PDFs pipeline: inspect_file + Qt validation.
                dialog.add_paths([str(path)], quiet=True)
                self.assertEqual(dialog.file_list.count(), 1)
                self.assertEqual(dialog._records()[0]['pages'], 1)
            finally:
                dialog.close()
                owner.close()


if __name__ == '__main__':
    unittest.main(verbosity=2)
