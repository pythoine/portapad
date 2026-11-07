# Portapad 0.0.3-exp5 — drag-to-join QA

This experiment keeps the exp4 PDF joining backend unchanged and tests only the new drag/drop routing.

1. In **View → Behaviour**, confirm three mutually exclusive choices appear when PDF joining is enabled: active window, new window, and **Drag and drop to join PDFs…**.
2. Choose **Drag and drop to join PDFs…**, restart Portapad, and confirm the choice persists.
3. Drop two or more PDFs from the file manager. **Join PDFs — Portapad** must open with exactly those dropped PDFs already loaded, in drop order.
4. With another PDF already open in Portapad, drop two different PDFs. The currently open PDF must not be inserted into the organiser.
5. Drop one PDF. The organiser must open with that one PDF; **Join…** stays disabled until another PDF is added.
6. Reorder the dropped PDFs in the organiser, join them, and verify page ordering/page count as in exp4.
7. Drop a mixture of PDFs and non-PDF files. PDFs should populate the organiser and Portapad should report the ignored non-PDF files without cancelling the join workflow.
8. Confirm **File → Join PDFs…** still behaves as before and may preload the current PDF.
9. Launch with `--disable-pdf-join`. **File → Join PDFs…** and the drag-to-join Behaviour choice must be absent. If drag-to-join was the saved preference, dropping a PDF during this launch must use normal active-window opening. The saved preference must not be rewritten.
10. Relaunch without `--disable-pdf-join`; the previously saved drag-to-join preference should reappear.
11. Repeat portable backend tests from EXP4_OPTIONAL_JOIN_QA.md with pypdf removed and host `pdfunite` available; drag-to-join must use `system pdfunite`.
12. AppImage/Windows retain the bundled-pypdf self-test and should use the packaged backend regardless of host `pdfunite`.
