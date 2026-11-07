# Portapad 0.0.3-exp4 — optional Join PDFs QA

Exp4 is based on stable 0.0.2-r2 and contains no highlight/Annotate feature. Stable 0.0.2-r2 remains unchanged.

## Portable source matrix

1. With `pdfunite` on PATH and pypdf absent, launch Portapad and open **File → Join PDFs…**. The dialog must say `Backend: system pdfunite`. Join two PDFs and verify output page count/order.
2. Temporarily hide/remove `pdfunite` from PATH, install pypdf into the same Python environment, relaunch and confirm the dialog says `Backend: optional pypdf`. Repeat the merge.
3. With neither backend available, Portapad itself must still start normally. Clicking **Join PDFs…** must explain how to install either backend and must not crash.
4. Launch `python3 main.py --disable-pdf-join`. **Join PDFs…** must be hidden and Portapad must not probe pdfunite or import pypdf.
5. Confirm `requirements.txt` contains only the core PyQt6 dependency and pypdf is confined to `requirements-optional-pdf-join.txt`.

## AppImage / Windows

6. Build the AppImage normally. Its build venv, AppDir, and finished AppImage must pass the bundled-pypdf PDF join self-test.
7. Run the AppImage on a host where `pdfunite` is absent. Join PDFs must still work through bundled pypdf.
8. Build Windows portable. Its finished executable must pass `--portapad-pdf-join-self-test` and Join PDFs must work without a system pdfunite.

## Safety

9. Reordering in the organiser determines output order.
10. Output may not equal any input path. Existing unrelated output requires confirmation.
11. Invalid signatures, files over 512 MiB, more than 64 sources, more than 20,000 aggregate pages, or over 2 GiB aggregate input must be rejected.
12. Cancel during joining; no partial destination should replace the requested output.
13. The produced temporary PDF must reopen through Qt PDF and match the exact expected page count before atomic replacement.
