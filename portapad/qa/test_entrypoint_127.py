#!/usr/bin/env python3
"""Universal source entry-point contract; runnable with no Qt installed."""
from __future__ import annotations
import ast
import contextlib
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


class UniversalEntryTests(unittest.TestCase):
    def test_canonical_launcher_import_and_deferred_application_import(self):
        source = (ROOT / 'main.py').read_text(encoding='utf-8')
        tree = ast.parse(source)
        self.assertNotIn('runpy', source)
        imports = [node for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        self.assertIn('portapad.portapad', [node.module for node in imports])
        self.assertIn('portapad.version', [node.module for node in imports])
        self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                             and node.func.id == 'exec' for node in ast.walk(tree)))

    def test_version_from_other_cwd_without_site_or_gui(self):
        with tempfile.TemporaryDirectory(prefix='PortaPad Unicode é ') as tmp:
            minimal=Path(tmp)/'portable folder é'
            minimal.mkdir()
            (minimal/'portapad').mkdir()
            for source, target in ((ROOT/'main.py',minimal/'main.py'),
                                   (ROOT/'portapad/__init__.py',minimal/'portapad/__init__.py'),
                                   (ROOT/'portapad/version.py',minimal/'portapad/version.py')):
                shutil.copy2(source,target)
            home=Path(tmp)/'home';home.mkdir()
            env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',HOME=str(home),XDG_CONFIG_HOME=str(home))
            for command in ([sys.executable,'-S',str(minimal/'main.py'),'--version'],
                            [str(minimal/'main.py'),'--version'] if os.name!='nt' else None):
                if command is None:continue
                result=subprocess.run(command,cwd=home,env=env,capture_output=True,text=True,timeout=15)
                self.assertEqual((result.returncode,result.stdout,result.stderr),
                                 (0,'PortaPad 1.2.8\n',''))
            self.assertEqual(list(home.iterdir()),[])

    def test_version_import_is_safe(self):
        with patch.object(sys,'argv',['main.py','--version']):
            spec=importlib.util.spec_from_file_location('portapad_public_launcher_qa',ROOT/'main.py')
            module=importlib.util.module_from_spec(spec)
            buffer=io.StringIO()
            with contextlib.redirect_stdout(buffer):
                spec.loader.exec_module(module)
                self.assertEqual(module.main(),0)
            self.assertEqual(buffer.getvalue(),'PortaPad 1.2.8\n')
            self.assertNotIn('PyQt6',sys.modules)

    def test_main_forwards_normal_arguments_to_canonical_app(self):
        spec=importlib.util.spec_from_file_location('portapad_public_launcher_call',ROOT/'main.py')
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        recorded=[]
        fake=types.ModuleType('portapad.portapad')
        def fake_main():
            recorded.append(sys.argv[:]);return 43
        fake.main=fake_main
        with patch.dict(sys.modules,{'portapad.portapad':fake}):
            with patch.object(sys,'argv',['main.py','/tmp/name é.pdf','--disable-pdf-join']):
                self.assertEqual(module.main(),43)
        self.assertEqual(recorded,[['main.py','/tmp/name é.pdf','--disable-pdf-join']])

    def test_source_manifest_uses_portable_source_root_paths(self):
        entries = (ROOT / 'portapad/SOURCE_MANIFEST.sha256').read_text(encoding='utf-8').splitlines()
        self.assertTrue(entries)
        names=[]
        for line in entries:
            digest, name = line.split('  ', 1)
            self.assertRegex(digest, r'^[0-9a-f]{64}$')
            self.assertNotIn('\\', name)
            self.assertNotIn(':', name.split('/')[0])
            self.assertFalse(name.startswith('/'))
            self.assertTrue(name and all(part not in ('', '.', '..') for part in name.split('/')))
            self.assertEqual(name, Path(name).as_posix())
            names.append(name)
        self.assertEqual(len(names), len(set(names)))
        self.assertIn('LICENSE', names)
        self.assertIn('README.md', names)
        self.assertIn('main.py', names)

    def test_source_manifest_identity_and_license(self):
        manifest=json.loads((ROOT/'suite-pythoine-component.json').read_text())
        self.assertEqual(manifest['portable_command'],['main.py'])
        self.assertEqual(manifest['desktop_id'],'io.github.brunonlinespace.portapad')
        self.assertEqual(manifest['version'],'1.2.8')
        self.assertEqual((ROOT/'LICENSE').read_bytes(),(ROOT/'portapad/LICENSE').read_bytes())
        self.assertEqual((ROOT/'main.py').stat().st_mode & stat.S_IXUSR,stat.S_IXUSR)
        app=(ROOT/'portapad/portapad.py').read_text()
        self.assertIn('application.setDesktopFileName(DESKTOP_ID)',app)
        self.assertIn('from .pdf_join import (',app)
        self.assertIn('from .appearance import (',app)
        self.assertIn('from .keyboard_shortcuts import KeyboardShortcutsDialog',app)
        self.assertIn('from .version import APP_NAME, APP_VERSION',app)
        shortcuts=(ROOT/'portapad/keyboard_shortcuts.py').read_text()
        self.assertIn('from .appearance import ThemedComboBox',shortcuts)


if __name__=='__main__':
    unittest.main()
