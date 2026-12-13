#!/usr/bin/env python3
"""Build and validate editable manuscript DOCX/PDF exports from the canonical Markdown."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from lxml import etree
from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "paper" / "manuscript_final.md"
DEFAULT_DOCX = ROOT / "paper" / "manuscript_final.docx"
DEFAULT_PDF = ROOT / "delivery_pdf" / "manuscript_final.pdf"
READER = "markdown-smart-implicit_figures+tex_math_single_backslash+tex_math_dollars"
PANDOC_VERSION = "3.1.3"
LIBREOFFICE_VERSION = "24.2.7.2"
POPPLER_VERSION = "24.02.0"
LXML_VERSION = "6.1.3"
PYPDF_VERSION = "6.18.1"

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
DC = "{http://purl.org/dc/elements/1.1/}"
CP = "{http://schemas.openxmlformats.org/package/2006/metadata/core-properties}"
NS = {"w": W[1:-1], "m": M[1:-1], "wp": WP[1:-1]}


class ExportError(RuntimeError):
    pass


def command(args: list[str], *, cwd: Path = ROOT) -> str:
    try:
        result = subprocess.run(
            args,
            cwd=cwd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            check=False,
        )
    except OSError as exc:
        raise ExportError(f"Cannot run {args[0]!r}: {exc}") from exc
    if result.returncode:
        raise ExportError(
            f"Command failed ({result.returncode}): {' '.join(args)}\n{result.stdout[-5000:]}"
        )
    return result.stdout


def require_version(binary: str, args: list[str], pattern: str, expected: str) -> None:
    output = command([binary, *args])
    match = re.search(pattern, output, flags=re.IGNORECASE | re.MULTILINE)
    if not match:
        raise ExportError(f"Could not identify {binary} version from: {output.splitlines()[:2]}")
    actual = match.group(1)
    if actual != expected:
        raise ExportError(f"{binary} {expected} is required; found {actual}.")


def check_toolchain() -> dict[str, str]:
    if sys.version_info[:2] != (3, 12):
        raise ExportError(f"Python 3.12 is required; found {sys.version.split()[0]}.")
    if etree.LXML_VERSION[:3] != tuple(int(part) for part in LXML_VERSION.split(".")):
        raise ExportError(f"lxml {LXML_VERSION} is required; found {etree.LXML_VERSION}.")
    from pypdf import __version__ as installed_pypdf

    if installed_pypdf != PYPDF_VERSION:
        raise ExportError(f"pypdf {PYPDF_VERSION} is required; found {installed_pypdf}.")
    require_version("pandoc", ["--version"], r"^pandoc\s+(\S+)", PANDOC_VERSION)
    require_version(
        "libreoffice", ["--version"], r"^LibreOffice\s+(\S+)", LIBREOFFICE_VERSION
    )
    require_version("pdftotext", ["-v"], r"pdftotext version\s+(\S+)", POPPLER_VERSION)
    require_version("pdfinfo", ["-v"], r"pdfinfo version\s+(\S+)", POPPLER_VERSION)
    require_version("pdftoppm", ["-v"], r"pdftoppm version\s+(\S+)", POPPLER_VERSION)
    return {
        "python": sys.version.split()[0],
        "pandoc": PANDOC_VERSION,
        "libreoffice": LIBREOFFICE_VERSION,
        "poppler": POPPLER_VERSION,
        "lxml": LXML_VERSION,
        "pypdf": PYPDF_VERSION,
    }


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\u00a0", " ")).strip()


def markdown_title(text: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    raise ExportError("The canonical Markdown has no level-one title.")


def plain_inline(node: object) -> str:
    parts: list[str] = []

    def visit(value: object) -> None:
        if isinstance(value, list):
            for item in value:
                visit(item)
        elif isinstance(value, dict):
            tag = value.get("t")
            content = value.get("c")
            if tag == "Str":
                parts.append(str(content))
            elif tag in {"Space", "SoftBreak", "LineBreak"}:
                parts.append(" ")
            elif tag == "Code" and isinstance(content, list) and len(content) > 1:
                parts.append(str(content[1]))
            elif tag == "Math" and isinstance(content, list) and len(content) > 1:
                parts.append(str(content[1]))
            elif content is not None:
                visit(content)

    visit(node)
    return normalize("".join(parts))


def parse_source_ast(source_text: str) -> dict:
    ast_text = command(
        ["pandoc", f"--from={READER}", "--to=json", "paper/manuscript_final.md"]
    )
    try:
        ast = json.loads(ast_text)
    except json.JSONDecodeError as exc:
        raise ExportError(f"Pandoc returned invalid JSON: {exc}") from exc
    return ast


def source_visible_stream(ast: dict) -> tuple[str, Counter, list[str], int]:
    parts: list[str] = []
    counts: Counter = Counter()
    image_alts: list[str] = []
    standalone_relations = 0
    block_tags = {
        "Plain", "Para", "LineBlock", "CodeBlock", "RawBlock", "BlockQuote",
        "OrderedList", "BulletList", "DefinitionList", "Header", "HorizontalRule",
        "Table", "Div", "Figure", "Null",
    }

    def visit(node: object) -> None:
        nonlocal standalone_relations
        if isinstance(node, list):
            for item in node:
                visit(item)
            return
        if not isinstance(node, dict):
            return
        tag = node.get("t")
        content = node.get("c")
        is_block = tag in block_tags
        if is_block:
            parts.append(" ")
        if tag == "Str":
            parts.append(str(content))
        elif tag in {"Space", "SoftBreak", "LineBreak"}:
            parts.append(" ")
        elif tag == "Code" and isinstance(content, list) and len(content) > 1:
            parts.append(str(content[1]))
        elif tag == "CodeBlock" and isinstance(content, list) and len(content) > 1:
            parts.append(str(content[1]))
        elif tag == "Math" and isinstance(content, list) and len(content) > 1:
            counts["math"] += 1
            math_source = str(content[1])
            if math_source.strip() == ">0":
                parts.append(">0")
                standalone_relations += 1
            else:
                parts.append(" <MATH> ")
        elif tag == "Image" and isinstance(content, list) and len(content) > 1:
            counts["image"] += 1
            image_alts.append(plain_inline(content[1]))
            parts.append(" <IMAGE> ")
        elif tag == "Table":
            counts["table"] += 1
            visit(content)
        elif tag == "Link" and isinstance(content, list) and len(content) > 1:
            visit(content[1])
        elif tag in {"RawInline", "RawBlock"} and isinstance(content, list) and len(content) > 1:
            parts.append(str(content[1]))
        elif content is not None:
            visit(content)
        if is_block:
            parts.append(" ")

    visit(ast.get("blocks", []))
    return "".join(parts), counts, image_alts, standalone_relations


def element_text(element: etree._Element, tags: tuple[str, ...]) -> str:
    return "".join(child.text or "" for child in element.iter() if child.tag in tags)


def set_run_size(run: etree._Element) -> None:
    rpr = run.find(W + "rPr")
    if rpr is None:
        rpr = etree.Element(W + "rPr")
        run.insert(0, rpr)
    for local in ("sz", "szCs"):
        node = rpr.find(W + local)
        if node is None:
            node = etree.SubElement(rpr, W + local)
        node.set(W + "val", "16")


def set_cell_width(cell: etree._Element, width: int) -> None:
    tcpr = cell.find(W + "tcPr")
    if tcpr is None:
        tcpr = etree.Element(W + "tcPr")
        cell.insert(0, tcpr)
    tcw = tcpr.find(W + "tcW")
    if tcw is None:
        tcw = etree.SubElement(tcpr, W + "tcW")
    tcw.set(W + "w", str(width))
    tcw.set(W + "type", "dxa")


def set_table_widths(table: etree._Element, widths: list[int], expected_first_cell: str) -> None:
    rows = table.findall(W + "tr")
    if not rows:
        raise ExportError("A target table has no rows.")
    first_cells = rows[0].findall(W + "tc")
    if not first_cells or normalize(element_text(first_cells[0], (W + "t",))) != expected_first_cell:
        raise ExportError(
            f"Expected table beginning with {expected_first_cell!r}; refusing to alter a different table."
        )
    grid = table.find(W + "tblGrid")
    columns = [] if grid is None else grid.findall(W + "gridCol")
    if len(columns) != len(widths):
        raise ExportError(f"Expected {len(widths)} columns in the target table; found {len(columns)}.")
    if sum(widths) != 9360:
        raise ExportError("Custom table widths must equal the 9360-twip text area.")
    for column, width in zip(columns, widths):
        column.set(W + "w", str(width))
    for row in rows:
        cells = row.findall(W + "tc")
        if len(cells) != len(widths):
            raise ExportError("A target table row has a different number of cells from its grid.")
        for cell, width in zip(cells, widths):
            set_cell_width(cell, width)


def patch_docx(raw_docx: Path, output_docx: Path, title: str) -> None:
    with ZipFile(raw_docx, "r") as source_zip:
        try:
            core_before = etree.fromstring(source_zip.read("docProps/core.xml"))
            document = etree.fromstring(source_zip.read("word/document.xml"))
        except KeyError as exc:
            raise ExportError(f"Pandoc DOCX is missing required part {exc}.") from exc

        original_core_details = [
            (child.tag, child.text, tuple(sorted(child.attrib.items())))
            for child in core_before
            if child.tag != DC + "title"
        ]
        core = etree.fromstring(source_zip.read("docProps/core.xml"))
        title_node = core.find(DC + "title")
        if title_node is None:
            title_node = etree.SubElement(core, DC + "title")
        title_node.text = title

        relation_nodes = []
        for omath in list(document.iter(M + "oMath")):
            math_text = "".join(x.text or "" for x in omath.iter(M + "t"))
            if math_text.strip() == ">0":
                relation_nodes.append(omath)
        if len(relation_nodes) != 1:
            raise ExportError(
                f"Expected exactly one standalone >0 Office Math object; found {len(relation_nodes)}."
            )
        relation = relation_nodes[0]
        parent = relation.getparent()
        text_run = etree.Element(W + "r")
        text = etree.SubElement(text_run, W + "t")
        text.text = ">0"
        parent.replace(relation, text_run)

        tables = document.findall(".//" + W + "tbl")
        if len(tables) != 5:
            raise ExportError(f"Expected five manuscript tables; found {len(tables)}.")
        for table in tables:
            for row in table.findall(W + "tr"):
                trpr = row.find(W + "trPr")
                if trpr is None:
                    trpr = etree.Element(W + "trPr")
                    row.insert(0, trpr)
                if trpr.find(W + "cantSplit") is None:
                    etree.SubElement(trpr, W + "cantSplit")
            for run in table.findall(".//" + W + "r"):
                set_run_size(run)
        set_table_widths(tables[3], [1800] + [1260] * 6, "Method")
        set_table_widths(tables[4], [2520] + [1710] * 4, "Policy")

        for paragraph in document.findall(".//" + W + "p"):
            para_text = element_text(paragraph, (W + "t", M + "t"))
            ppr = paragraph.find(W + "pPr")
            has_image = paragraph.find(".//" + W + "drawing") is not None
            is_caption = bool(re.match(r"^(?:Fig\.\s*\d+\.|Table\s+\d+\.)", normalize(para_text)))
            if not has_image and not is_caption:
                continue
            if ppr is None:
                ppr = etree.Element(W + "pPr")
                paragraph.insert(0, ppr)
            if is_caption and ppr.find(W + "keepLines") is None:
                etree.SubElement(ppr, W + "keepLines")
            if has_image and ppr.find(W + "keepNext") is None:
                etree.SubElement(ppr, W + "keepNext")

        new_core_details = [
            (child.tag, child.text, tuple(sorted(child.attrib.items())))
            for child in core
            if child.tag != DC + "title"
        ]
        if original_core_details != new_core_details:
            raise ExportError("DOCX author/creation metadata changed while setting its title.")

        with ZipFile(output_docx, "w", compression=ZIP_DEFLATED) as output_zip:
            for info in source_zip.infolist():
                data = source_zip.read(info.filename)
                if info.filename == "word/document.xml":
                    data = etree.tostring(
                        document, xml_declaration=True, encoding="UTF-8", standalone=True
                    )
                elif info.filename == "docProps/core.xml":
                    data = etree.tostring(core, xml_declaration=True, encoding="UTF-8", standalone=True)
                output_zip.writestr(info, data)


def set_pdf_title(input_pdf: Path, output_pdf: Path, title: str) -> None:
    reader = PdfReader(input_pdf)
    writer = PdfWriter()
    writer.clone_document_from_reader(reader)
    old_metadata = {
        key: str(value) for key, value in (reader.metadata or {}).items() if value is not None
    }
    metadata = dict(old_metadata)
    metadata["/Title"] = title
    writer.add_metadata(metadata)
    with output_pdf.open("wb") as stream:
        writer.write(stream)
    new_metadata = {
        key: str(value) for key, value in (PdfReader(output_pdf).metadata or {}).items() if value is not None
    }
    for key, value in old_metadata.items():
        if key != "/Title" and new_metadata.get(key) != value:
            raise ExportError(f"PDF metadata field {key} changed unexpectedly.")


def build_exports(work: Path, title: str) -> tuple[Path, Path]:
    raw_docx = work / "pandoc_raw.docx"
    docx = work / "manuscript_final.docx"
    pdf_dir = work / "lo_pdf"
    pdf_dir.mkdir()
    run_profile = (work / "lo_profile").resolve()
    run_profile.mkdir()
    command(
        [
            "pandoc",
            f"--from={READER}",
            "--to=docx",
            "--standalone",
            "--resource-path=.:paper:figures",
            "--output",
            str(raw_docx),
            "paper/manuscript_final.md",
        ]
    )
    patch_docx(raw_docx, docx, title)
    command(
        [
            "libreoffice",
            f"-env:UserInstallation={run_profile.as_uri()}",
            "--headless",
            "--convert-to",
            "pdf",
            "--outdir",
            str(pdf_dir),
            str(docx),
        ]
    )
    raw_pdf = pdf_dir / "manuscript_final.pdf"
    if not raw_pdf.is_file():
        raise ExportError("LibreOffice did not create the expected PDF.")
    titled_pdf = work / "manuscript_final_titled.pdf"
    set_pdf_title(raw_pdf, titled_pdf, title)
    return docx, titled_pdf


def docx_visible_text(docx: Path) -> tuple[str, Counter, list[str], etree._Element, str, int]:
    with ZipFile(docx, "r") as archive:
        document = etree.fromstring(archive.read("word/document.xml"))
        core = etree.fromstring(archive.read("docProps/core.xml"))
        media_count = sum(
            1 for name in archive.namelist() if name.startswith("word/media/") and not name.endswith("/")
        )
    parts: list[str] = []
    counts: Counter = Counter()

    def visit(element: etree._Element) -> None:
        if element.tag == M + "oMath":
            counts["math"] += 1
            parts.append(" <MATH> ")
            return
        if element.tag == W + "drawing":
            counts["image"] += 1
            parts.append(" <IMAGE> ")
            return
        if element.tag == W + "t":
            parts.append(element.text or "")
            return
        if element.tag in {W + "tab", W + "br", W + "cr"}:
            parts.append(" ")
            return
        if element.tag == W + "p":
            parts.append(" ")
        for child in element:
            visit(child)
        if element.tag == W + "p":
            parts.append(" ")

    visit(document)
    counts["table"] = len(document.findall(".//" + W + "tbl"))
    alt_text = document.xpath(".//wp:docPr/@descr", namespaces=NS)
    title_nodes = core.findall(DC + "title")
    title = title_nodes[0].text or "" if title_nodes else ""
    return "".join(parts), counts, alt_text, document, title, media_count


def validate_docx(
    docx: Path,
    source_text: str,
    source_stream: str,
    source_counts: Counter,
    image_alts: list[str],
    standalone_relations: int,
    title: str,
) -> None:
    actual, counts, actual_alts, document, docx_title, media_count = docx_visible_text(docx)
    if normalize(actual) != normalize(source_stream):
        raise ExportError(
            "DOCX visible text differs from the canonical Markdown. "
            f"Normalized lengths: source={len(normalize(source_stream))}, DOCX={len(normalize(actual))}."
        )
    if source_counts["math"] != 146 or standalone_relations != 1 or counts["math"] != 145:
        raise ExportError(
            f"Unexpected math structure: source={source_counts['math']}, standalone={standalone_relations}, DOCX={counts['math']}."
        )
    if source_counts["image"] != 4 or counts["image"] != 4 or media_count != 4 or counts["table"] != 5:
        raise ExportError(
            f"Unexpected manuscript structure: source images/tables={source_counts['image']}/{source_counts['table']}, "
            f"DOCX drawings/media/tables={counts['image']}/{media_count}/{counts['table']}."
        )
    if actual_alts != image_alts:
        raise ExportError(f"DOCX image alt text differs from Markdown: {actual_alts!r}")
    if docx_title != title:
        raise ExportError(f"DOCX core title metadata is {docx_title!r}, expected {title!r}.")
    if normalize(actual).count(normalize(title)) != 1:
        raise ExportError("The manuscript title does not appear exactly once in the DOCX body.")
    if normalize(source_text) == "":
        raise ExportError("The canonical Markdown source is empty.")

    tables = document.findall(".//" + W + "tbl")
    rows = [row for table in tables for row in table.findall(W + "tr")]
    if not rows or any(row.find(W + "trPr/" + W + "cantSplit") is None for row in rows):
        raise ExportError("Every DOCX table row must have the non-splitting formatting rule.")
    for table in tables:
        for run in table.findall(".//" + W + "r"):
            rpr = run.find(W + "rPr")
            if rpr is None or rpr.find(W + "sz") is None or rpr.find(W + "sz").get(W + "val") != "16":
                raise ExportError("A DOCX table text run is missing the validated 8 pt formatting.")
    for table, expected_count in ((tables[3], 7), (tables[4], 5)):
        grid = table.find(W + "tblGrid")
        cols = [] if grid is None else grid.findall(W + "gridCol")
        if len(cols) != expected_count or sum(int(col.get(W + "w", "0")) for col in cols) != 9360:
            raise ExportError("The adjusted table column widths are missing or invalid.")


def pdf_text(pdf: Path) -> str:
    return command(["pdftotext", "-layout", str(pdf), "-"])


def render_pdf_pages(pdf: Path, work: Path, page_count: int) -> None:
    render_dir = work / "rendered_pages"
    render_dir.mkdir()
    prefix = render_dir / "page"
    command(["pdftoppm", "-r", "72", "-png", str(pdf), str(prefix)])
    pages = sorted(render_dir.glob("page-*.png"))
    if len(pages) != page_count:
        raise ExportError(f"PDF renderer produced {len(pages)} page images for {page_count} PDF pages.")
    for page in pages:
        header = page.read_bytes()[:24]
        if len(header) != 24 or header[:8] != b"\x89PNG\r\n\x1a\n":
            raise ExportError(f"Rendered page is not a valid PNG: {page.name}.")
        width, height = struct.unpack(">II", header[16:24])
        if width < 400 or height < 500:
            raise ExportError(f"Rendered page dimensions are unexpectedly small: {page.name} ({width}x{height}).")


def validate_pdf(pdf: Path, title: str, image_alts: list[str], work: Path) -> int:
    reader = PdfReader(pdf)
    page_count = len(reader.pages)
    if page_count < 1:
        raise ExportError("The PDF contains no pages.")
    for index, page in enumerate(reader.pages, start=1):
        box = page.mediabox
        width, height = float(box.width), float(box.height)
        if abs(width - 612) > 1 or abs(height - 792) > 1:
            raise ExportError(f"PDF page {index} is not US Letter size: {width:.2f}x{height:.2f} pt.")
    metadata_title = (reader.metadata or {}).title
    if metadata_title != title:
        raise ExportError(f"PDF title metadata is {metadata_title!r}, expected {title!r}.")
    extracted = pdf_text(pdf)
    visible = normalize(extracted)
    if visible.count(normalize(title)) != 1:
        raise ExportError("The PDF title does not appear exactly once in extracted visible text.")
    for number in range(1, 5):
        caption = f"Fig. {number}."
        if visible.count(caption) != 1:
            raise ExportError(f"Expected the visible figure caption {caption!r} exactly once.")
    for number in range(1, 6):
        caption = f"Table {number}."
        if visible.count(caption) != 1:
            raise ExportError(f"Expected the visible table caption {caption!r} exactly once.")
    if "€/kWh >0" not in visible:
        raise ExportError("The standalone >0 relation is missing or misrendered in PDF text extraction.")
    if "Limitations and required author actions" not in visible or "9. Conclusion" not in visible:
        raise ExportError("PDF extracted text is missing the closing manuscript sections.")
    for alt in image_alts:
        if alt and normalize(alt) in visible:
            raise ExportError(f"An image alt description became duplicate visible PDF text: {alt!r}.")
    render_pdf_pages(pdf, work, page_count)
    return page_count


def stage_copy(source: Path, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=f".{destination.name}.", suffix=".stage", dir=destination.parent)
    staged = Path(name)
    try:
        with os.fdopen(fd, "wb") as output, source.open("rb") as input_stream:
            shutil.copyfileobj(input_stream, output)
            output.flush()
            os.fsync(output.fileno())
        os.chmod(staged, stat.S_IMODE(source.stat().st_mode) or 0o644)
    except Exception:
        staged.unlink(missing_ok=True)
        raise
    return staged


def install_pair(docx_source: Path, docx_dest: Path, pdf_source: Path, pdf_dest: Path) -> None:
    pairs = [(docx_source, docx_dest), (pdf_source, pdf_dest)]
    staged: list[tuple[Path, Path]] = []
    backups: dict[Path, Path | None] = {}
    installed: list[Path] = []
    try:
        for source, destination in pairs:
            staged.append((stage_copy(source, destination), destination))
        for _, destination in pairs:
            backups[destination] = stage_copy(destination, destination) if destination.exists() else None
        for stage, destination in staged:
            os.replace(stage, destination)
            installed.append(destination)
    except Exception:
        for destination in reversed(installed):
            backup = backups.get(destination)
            if backup is None:
                destination.unlink(missing_ok=True)
            elif backup.exists():
                os.replace(backup, destination)
        raise
    finally:
        for stage, _ in staged:
            stage.unlink(missing_ok=True)
        for backup in backups.values():
            if backup is not None:
                backup.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check-only",
        action="store_true",
        help="build and validate in a temporary directory without replacing any exports",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="write validated files as manuscript_final.docx/.pdf in this directory instead of repository paths",
    )
    args = parser.parse_args()

    try:
        versions = check_toolchain()
        source_bytes = SOURCE.read_bytes()
        source_text = source_bytes.decode("utf-8")
        source_hash = hashlib.sha256(source_bytes).hexdigest()
        title = markdown_title(source_text)
        ast = parse_source_ast(source_text)
        source_stream, source_counts, image_alts, standalone_relations = source_visible_stream(ast)
        if source_counts["math"] != 146 or source_counts["image"] != 4 or source_counts["table"] != 5:
            raise ExportError(
                f"Canonical source structure changed: {source_counts['math']} math, "
                f"{source_counts['image']} images, {source_counts['table']} tables."
            )
        if standalone_relations != 1:
            raise ExportError(f"Expected one standalone >0 relation in Markdown; found {standalone_relations}.")

        with tempfile.TemporaryDirectory(prefix="pv-battery-paper-export-") as temporary:
            work = Path(temporary)
            docx, pdf = build_exports(work, title)
            validate_docx(
                docx,
                source_text,
                source_stream,
                source_counts,
                image_alts,
                standalone_relations,
                title,
            )
            pages = validate_pdf(pdf, title, image_alts, work)
            if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != source_hash:
                raise ExportError("The canonical Markdown source changed during export.")

            if args.check_only:
                destinations = "check-only; repository files unchanged"
            else:
                if args.output_dir is None:
                    docx_dest, pdf_dest = DEFAULT_DOCX, DEFAULT_PDF
                else:
                    output_dir = args.output_dir.resolve()
                    docx_dest = output_dir / "manuscript_final.docx"
                    pdf_dest = output_dir / "manuscript_final.pdf"
                install_pair(docx, docx_dest, pdf, pdf_dest)
                destinations = f"DOCX={docx_dest}; PDF={pdf_dest}"

            print(
                "EXPORT VALIDATED: "
                f"title once; 146 source math nodes (145 Office Math + editable >0 text); "
                f"4 images with exact alt text; 5 tables; {pages} Letter pages; "
                f"all PDF pages rendered; source SHA-256={source_hash}."
            )
            print("Toolchain: " + ", ".join(f"{key}={value}" for key, value in versions.items()))
            print("Outputs: " + destinations)
        return 0
    except (ExportError, OSError, ValueError, KeyError, etree.XMLSyntaxError) as exc:
        print(f"EXPORT FAILED: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
