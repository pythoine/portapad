# Nuxpad to Portapad porting notes

## Reused foundations

- PyQt6 application and top-level window structure
- Strong-reference multi-window registry
- Native menu bar and toolbar menu-button presentation
- Four toolbar/search layouts
- Active-window/new-window drag-and-drop preference
- Atomic JSON preference writes
- AppImage-only dark/light stylesheet mechanism
- Cross-platform external-application launch handling
- Portable icon binding and status-bar conventions

## Replaced subsystems

- `QPlainTextEdit` and line-number gutter → `QPdfDocument` and `QPdfView`
- Text editing, save, encoding, newline, replace, symbols, list, and header/footer code → PDF navigation, zoom, search, printing, properties, and read-only file operations
- Text counters → page and zoom status
- Text-file validation → PDF signature, size, and page-count checks

## Portable source-tree convention

RC10 moves Portapad to the same two-item outer-root convention used by newer pad-family source releases:

```text
<extracted Portapad folder>/
├── main.py
└── portapad/
    ├── LICENSE
    ├── README.md
    ├── SOURCE_MANIFEST.sha256
    ├── requirements.txt
    ├── appimage/
    ├── assets/
    ├── docs/
    ├── portable/
    ├── source/
    ├── tools/
    └── windows/
```

The outer `main.py` resolves the canonical source from its own `__file__` path rather than the current working directory. All implementation, assets, documentation, QA, packaging scripts, and generated build/dist locations belong beneath `portapad/`.

RC10 was rebuilt from the complete RC8 packaging tree and then overlaid with the RC9/RC10 touchscreen source and QA changes. This avoids treating the former three-file RC10 delta as a complete distributable source tree.

## Packaging ownership

The AppImage builder creates the AppImage and its release evidence under `portapad/dist/`. It does not copy the AppImage into a user's application directory and does not write a host `~/.local/share/applications/` entry. Installation, repair, or removal of host desktop integration remains a separate concern.

## Naming transition

The active application name, executable, source, icon, desktop ID, package paths, output artifacts, and preferences use **Portapad**. The former Porta configuration path is referenced only for one-time preference migration and remains untouched as a backup.

## 0.0.1 boundaries

Only local files are accepted. The application does not expose PDF editing, annotations, forms, OCR, signatures, attachments, or JavaScript. Search works only when a PDF contains an extractable text layer.
