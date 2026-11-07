# Portapad 0.0.3-exp6 — active-PDF drag-to-join QA

This experiment changes only exp5 drag-to-join preloading. The exp4 hybrid PDF joining backend remains unchanged.

1. Open `active.pdf` in Portapad. In **View → Behaviour**, select **Drag and drop to join PDFs…**.
2. Drop `second.pdf`. **Join PDFs — Portapad** must open with `active.pdf` first and `second.pdf` second. **Join…** must already be enabled.
3. With `active.pdf` still open, drop `second.pdf` and `third.pdf` together. The organiser must contain `active.pdf`, `second.pdf`, `third.pdf` in that order.
4. Drop the currently active `active.pdf` together with another PDF. `active.pdf` must appear only once.
5. Start Portapad with no document open and drop two PDFs. The organiser must contain only those dropped PDFs in drop order.
6. With an active PDF open, drop one non-PDF plus one PDF. The active PDF and dropped PDF must populate the organiser; the non-PDF must be reported as ignored.
7. Reorder entries, join them, and verify the resulting page order and exact page count.
8. Confirm **File → Join PDFs…** still preloads the current PDF as before.
9. Confirm `--disable-pdf-join` still hides both **File → Join PDFs…** and the drag-to-join Behaviour option for that launch.
10. With pypdf removed and host `pdfunite` present, confirm the organiser reports/uses `system pdfunite`.
11. AppImage and Windows must continue using their bundled pypdf backend and pass the existing PDF-join self-test.
