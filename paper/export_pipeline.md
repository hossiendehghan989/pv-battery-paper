# Reproducible manuscript export

## Source and outputs

The canonical source is `paper/manuscript_final.md`. Its referenced figures are embedded from the repository’s `figures/` tree. The export produces an editable Word document at `paper/manuscript_final.docx` and a PDF at `delivery_pdf/manuscript_final.pdf`. The exporter reads the manuscript and figures but never edits manuscript text, claims, results, citations, author details, data, or declarations.

## Run the one-time build

Install the locked Python packages and use the tested command-line tools, then run:

```bash
python3 -m pip install -r requirements-export.lock.txt
make paper-export-check
make paper-export
```

`make paper-export-check` builds and validates in a temporary directory without changing either tracked export. `make paper-export` stages both files, performs all checks, and replaces the two deliverables only after validation passes. The script also accepts `--output-dir PATH` for a validated build outside the repository.

## Tested toolchain

- Python 3.12 (tested with 3.12.3)
- Pandoc 3.1.3
- LibreOffice 24.2.7.2
- Poppler utilities 24.02.0 (`pdftotext`, `pdfinfo`, and `pdftoppm`)
- `lxml` 6.1.3 and `pypdf` 6.18.1, pinned in `requirements-export.lock.txt`

The exporter stops rather than silently building with a different tool version. If the canonical manuscript’s expected structural counts change, review the content and update the assertions deliberately before exporting.

## What is checked

The script hashes the Markdown before and after export; checks the DOCX’s normalized visible text against the Pandoc Markdown parse; verifies the title appears once and matches the source H1; checks the four image descriptions, five tables, embedded image files, and equation-object count; and confirms the DOCX core title. For the PDF it checks the title metadata and visible title, all five table captions and four figure captions, Letter page dimensions, key closing sections, and the preserved `>0` relation. It also renders every PDF page with Poppler and validates each resulting page image.

With the current source and toolchain, the PDF is 37 US Letter pages. The DOCX uses 8 pt table text, prevents table rows and captions from splitting, and gives the first columns of Tables 4–5 enough width for their policy labels. These are layout-only adjustments.

## Compatibility note

LibreOffice renders the isolated `$>0$` Office Math object incorrectly as `¿`. The pipeline therefore keeps that exact relation as an ordinary editable Word text run; the other 145 source math objects remain Office Math. The current source contains 146 Pandoc math nodes in total, including that relation. The source-to-DOCX visible-text check confirms the relation is unchanged. Image alt descriptions remain in DOCX accessibility metadata rather than becoming duplicate visible captions.

The source H1 supplies the DOCX and PDF title metadata. No title page date or author information is added; conversion-generated file metadata is not manuscript text. Binary files may contain converter timestamps, so reproducibility is assessed through source/visible-text checks, document structure, PDF text, and rendered pages rather than assuming timestamp-independent byte-for-byte identity.

This is a one-time export workflow; it does not submit the manuscript or start recurring work.
