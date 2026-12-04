"""PDF pipeline: headless print of the styled HTML, then a PyMuPDF post-pass.

Chromium records in-document link targets as named destinations, so the
printed PDF already knows that #ch09 lives on page 81. The post-pass reads
that table for bookmark, running-head and contents page numbers. It uses the
contents link annotations to place each printed number and adds footer folios.
The manifest is a validated `PrintManifest`, so a missing anchor fails before
the browser is launched rather than after the print. Number glyphs use built-in Helvetica; CJK heads need a local system
font, subsetted before save, and degrade to a plain rule if none is there.

The subject index is the one thing that cannot be drawn on after the fact —
dozens of rows share an anchor and print near-identical lines — so it takes
two prints: `measure` learns which sheet each unit landed on, the folios are
written into the slots the rows already reserve, and the book is printed
again with them in place.
"""
from __future__ import annotations

from pathlib import Path
from contextlib import contextmanager
from threading import Event, Thread
import time

import fitz  # PyMuPDF

from .core import BuildError
from .print_manifest import PrintManifest

CJK_FONTS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simsun.ttc",
             "C:/Windows/Fonts/simhei.ttf",
             # the running head is drawn with a real face; on a runner without
             # any of these the Chinese heads/folios would be dropped silently
             "/System/Library/Fonts/PingFang.ttc",
             "/System/Library/Fonts/Supplemental/Songti.ttc",
             "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
             "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
             "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc"]
MARGIN = 48.0
INK = (0.42, 0.36, 0.26)
RULE = (0.82, 0.76, 0.62)
HEAD_BAND = 60.0      # anything painted above this is the running head
FOOT_BAND = 45.0      # ...and below the page bottom minus this is the folio


@contextmanager
def progress(label: str, *, interval: float = 15):
    """Keep blocking browser/save calls visible; the worker only writes logs."""
    started = time.monotonic()
    stopped = Event()

    def report(status):
        print(f"  pdf: {label}: {status} ({time.monotonic() - started:.1f}s)",
              flush=True)

    def heartbeat():
        while not stopped.wait(interval):
            report("still running")

    report("started")
    worker = Thread(target=heartbeat, name="pdf-progress", daemon=True)
    worker.start()
    status = "failed"
    try:
        yield
        status = "done"
    finally:
        stopped.set()
        worker.join()
        report(status)


def _page_progress(label: str, current: int, total: int, started: float) -> None:
    if current == 1 or current % 50 == 0 or current == total:
        print(f"  pdf: {label}: page {current}/{total} "
              f"({time.monotonic() - started:.1f}s)", flush=True)


def sheet_count(pdf_path: Path) -> int:
    """How many sheets the printed book runs to.

    README quotes a page count; this is the only honest way to get one, since
    the count follows whatever CJK face the build found on the machine."""
    doc = fitz.open(str(pdf_path))
    try:
        return doc.page_count
    finally:
        doc.close()


def _has_body(page) -> bool:
    lo, hi = HEAD_BAND, page.rect.height - FOOT_BAND

    def in_body(box):
        return (box.is_valid and box.width > 1 and box.height > 1
                and box.y0 > lo and box.y1 < hi)

    # Most sheets have prose. Avoid extracting drawings and image boxes once
    # a text block already proves there is content between the furniture bands.
    if any(in_body(fitz.Rect(block[:4])) for block in page.get_text("blocks")):
        return True
    if any(in_body(drawing["rect"]) for drawing in page.get_drawings()):
        return True
    for image in page.get_images(full=True):
        try:
            box = page.get_image_bbox(image)
        except Exception:                         # not painted on this page
            continue
        if in_body(box):
            return True
    return False


def empty_sheets(doc) -> list[int]:
    """1-based page numbers of sheets that carry nothing but furniture.

    A unit that ends a few lines above the text block used to leave a page
    behind with only a head and a folio on it — the reader turns a sheet and
    finds no prose at all. Text, vector drawing and image all count as body,
    so a plate that fills the block is never mistaken for a hole.
    """
    holes = []
    started = time.monotonic()
    for i, page in enumerate(doc):
        if not _has_body(page):
            holes.append(i + 1)
        _page_progress("body audit", i + 1, doc.page_count, started)
    return holes


def _launch(p, browser: str | None):
    if browser:
        try:
            return p.chromium.launch(executable_path=browser)
        except Exception:
            pass
    for kind in ("chrome", "msedge", None):
        try:
            return (p.chromium.launch(channel=kind) if kind
                    else p.chromium.launch())
        except Exception:
            continue
    raise BuildError("no Chromium/Edge available for PDF")


def _wait_for_images(page) -> None:
    """DOM readiness does not guarantee the book's raster plates can print."""
    try:
        page.evaluate("""async () => {
            let timer;
            const decoded = Promise.all(Array.from(document.images, async (image, index) => {
                image.loading = "eager";
                try {
                    await image.decode();
                    if (!image.naturalWidth || !image.naturalHeight) {
                        throw new Error("empty image");
                    }
                } catch (error) {
                    throw new Error(`image ${index + 1} (${image.alt || "unlabelled"}): ${error.message}`);
                }
            }));
            try {
                await Promise.race([decoded, new Promise((_, reject) => {
                    timer = setTimeout(() => reject(new Error("image decode timed out after 300s")), 300000);
                })]);
            } finally {
                clearTimeout(timer);
            }
        }""")
    except Exception as exc:
        raise BuildError(f"pdf: image readiness failed: {exc}") from exc


def _print_pdf(html_path: Path, raw: Path, browser: str | None) -> None:
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as e:
        raise BuildError("playwright required for PDF") from e
    with sync_playwright() as p:
        with progress("browser launch"):
            launched = _launch(p, browser)
        try:
            page = launched.new_page(viewport={"width": 1280, "height": 900})
            # A collected single-file edition can exceed 76 MB.
            with progress("HTML navigation"):
                page.goto(html_path.resolve().as_uri(), wait_until="domcontentloaded", timeout=300_000)
            with progress("font readiness"):
                try:
                    page.evaluate("() => document.fonts.ready.then(() => true)")
                except Exception:
                    pass
            page.emulate_media(media="print")
            with progress("image readiness"):
                _wait_for_images(page)
            with progress("Chromium print"):
                page.pdf(path=str(raw), format="A4", print_background=True,
                         prefer_css_page_size=True, margin={"top": "0", "bottom": "0",
                                                            "left": "0", "right": "0"})
        finally:
            launched.close()


def _destinations(doc, anchors: list[str]) -> dict[str, int]:
    """Read zero-based pages from Chromium's named destination table."""
    if not anchors:
        return {}
    names = doc.resolve_names()
    total = doc.page_count
    found: dict[str, int] = {}
    for anchor in anchors:
        page = names.get(anchor, {}).get("page")
        if isinstance(page, int) and 0 <= page < total:
            found[anchor] = page
    return found


def measure(html_path: Path, anchors: list[str],
            browser: str | None = None) -> dict[str, int]:
    """Print the book once only to learn which sheet each anchor landed on.

    The index needs this before the real print: a headword's page cannot be
    stamped as ink after the fact the way a contents row can, because dozens of
    rows share one anchor and print identical lines. So the numbers are measured
    here, written into the slots the HTML already reserves, and the book is
    printed again with them in place.
    """
    probe = html_path.with_name(html_path.stem + ".probe.pdf")
    with progress("measuring print"):
        _print_pdf(html_path, probe, browser)
    doc = fitz.open(probe)
    try:
        with progress("measure destination index"):
            found = _destinations(doc, anchors)
    finally:
        doc.close()
        probe.unlink(missing_ok=True)
    missing = sorted({a for a in anchors if a not in found})
    if missing:
        raise BuildError("pdf: measuring print has no destination for "
                         f"{missing[:8]}")
    return found


def folio_drift(dest: dict[str, int], folios: dict[str, int]) -> dict[str, tuple]:
    """Index anchors whose printed folio no longer matches where the unit lands.

    `dest` is 0-based from this print, `folios` the 1-based numbers written into
    the rows after the measuring print. Empty means the layout held: a row whose
    reserved slot turned out too narrow would repage the index *after* every
    number in it was measured.
    """
    return {a: (dest[a] + 1, got) for a, got in folios.items()
            if dest[a] + 1 != got}


def contents_span(hits: list[int], first_body: int) -> range:
    """Pages that may carry contents rows: the whole block before the body.

    `hits` are the pages before the body that carry the contents title. A
    contents that spans two or more pages repeats that title — as a running
    head, a continued label, or simply the same wording in a later volume's
    door — so the scan starts at the first hit. Rows themselves are still
    matched by anchor and full-width geometry, so a wider span can only add
    candidates that the row filter then rejects.
    """
    if not hits:
        raise BuildError("pdf: contents pages not found")
    return range(hits[0], first_body)


def _fit(text: str, width: float, size: float, width_of) -> str:
    if width_of(text) <= width:
        return text
    trimmed = text
    while trimmed and width_of(trimmed + "…") > width:
        trimmed = trimmed[:-1]
    return (trimmed + "…") if trimmed else ""


class _Head:
    """Running-head/folio ink: Helvetica for digits, a local system font for
    CJK. Widths come from the real face, so nothing is silently clipped."""

    def __init__(self, fontfile: str | None):
        self.fontfile = fontfile
        self.face = None
        if fontfile:
            try:
                self.face = fitz.Font(fontfile=fontfile)
            except Exception:
                self.fontfile = None

    def width(self, text: str, size: float) -> float:
        if self.face:
            return self.face.text_length(text, fontsize=size)
        return fitz.get_text_length(text, fontname="helv", fontsize=size)

    def draw(self, page, x: float, y: float, text: str, size: float,
             color: tuple) -> None:
        if self.face:
            # Reuse the face loaded for width measurement. Reopening a large
            # CJK font through insert_text on every page dominates this pass.
            writer = fitz.TextWriter(page.rect)
            writer.append((x, y), text, font=self.face, fontsize=size)
            # Chromium may leave its scale/clip active. TextWriter does not
            # restore the page's graphics state the way insert_text does.
            page.wrap_contents()
            writer.write_text(page, color=color)
        else:
            page.insert_text((x, y), text.encode("latin-1", "ignore").decode(),
                             fontsize=size, fontname="helv", color=color)


def _folio(head: _Head, page, n: int, total: int) -> None:
    """Centred footer folio: n / total, flanked by hairlines and tiny cinnabar dots."""
    text, size = f"{n} / {total}", 8.2
    rect = page.rect
    w = head.width(text, size)
    cx, y = rect.width / 2, rect.height - 26
    head.draw(page, cx - w / 2, y, text, size, INK)
    shape = page.new_shape()
    shape.draw_line((cx - w / 2 - 28, y - 2.8), (cx - w / 2 - 11, y - 2.8))
    shape.draw_line((cx + w / 2 + 11, y - 2.8), (cx + w / 2 + 28, y - 2.8))
    shape.finish(color=RULE, width=0.55)
    shape.commit()
    dot = page.new_shape()
    dot.draw_circle((cx - w / 2 - 7.5, y - 2.8), 1.0)
    dot.draw_circle((cx + w / 2 + 7.5, y - 2.8), 1.0)
    dot.finish(color=(0.61, 0.27, 0.19), fill=(0.61, 0.27, 0.19), width=0)
    dot.commit()


def _running_head(head: _Head, page, text: str, side: str) -> None:
    size = 8.0
    rect = page.rect
    text = _fit(text, (rect.width - 2 * MARGIN) * 0.62, size,
                lambda t: head.width(t, size))
    if not text:
        return
    w = head.width(text, size)
    x = MARGIN if side == "left" else rect.width - MARGIN - w
    head.draw(page, x, 39.5, text, size, INK)
    shape = page.new_shape()
    shape.draw_line((MARGIN, 46), (rect.width - MARGIN, 46))
    shape.finish(color=RULE, width=0.55)
    shape.commit()
    accent = page.new_shape()
    if side == "left":
        accent.draw_line((MARGIN, 46), (MARGIN + 22, 46))
    else:
        accent.draw_line((rect.width - MARGIN - 22, 46), (rect.width - MARGIN, 46))
    accent.finish(color=(0.61, 0.27, 0.19), width=1.15)
    accent.commit()


def build_pdf(html_path: Path, meta: PrintManifest, browser: str | None = None,
              folios: dict[str, int] | None = None,
              heads: tuple[tuple[str, str], ...] | None = None,
              verso_heads: tuple[tuple[str, str], ...] | None = None) -> Path:
    """Print and post-process one book.

    `heads` overrides the recto running-head labels (default: the bookmark
    labels). `verso_heads` optionally supplies the volume labels a collected
    edition wants on the left pages; a standalone book keeps its title there.
    Both maps are read through the printed destinations, so a label that does
    not resolve to a bookmarked section is refused before any ink is drawn.
    """
    raw = html_path.with_name(html_path.stem + ".raw.pdf")
    out = html_path.with_suffix(".pdf")
    with progress("final print"):
        _print_pdf(html_path, raw, browser)
    doc = fitz.open(raw)
    n = doc.page_count

    anchors = [entry.anchor for entry in meta.outline]
    front_a = meta.front_anchor
    anchors += list(meta.toc_rows) + [front_a]
    anchors += sorted({row.anchor for row in meta.index_rows})
    with progress("postprocess destination index"):
        dest = _destinations(doc, anchors)
    missing = sorted({a for a in anchors if a not in dest})
    if missing:
        doc.close()
        raise BuildError(f"pdf: no destination found for {missing[:8]}")

    # the index folios were measured on the previous print and written into the
    # rows; a number that has moved means the reserved slot changed the column
    # layout after all, and every folio in the book is now suspect
    if folios:
        moved = folio_drift(dest, folios)
        if moved:
            doc.close()
            raise BuildError(
                f"pdf: {len(moved)} index folio(s) moved between the measuring "
                f"print and this one ({list(moved.items())[:4]}) — a row must "
                "reserve the width its number needs")

    doc.set_toc([[entry.level, entry.label, dest[entry.anchor] + 1]
                 for entry in meta.outline])

    fontfile = next((f for f in CJK_FONTS if Path(f).exists()), None)
    if fontfile is None and meta.lang == "zh":
        doc.close()
        raise BuildError(
            "pdf: no CJK face available, so the running heads and folios "
            f"would lose every Chinese glyph (searched: {', '.join(CJK_FONTS)})")
    head = _Head(fontfile)
    book = meta.title
    head_slots = heads if heads is not None else meta.heads
    verso_slots = verso_heads or ()
    unknown = sorted({a for a, _label in head_slots + verso_slots} - set(dest))
    if unknown:
        doc.close()
        raise BuildError(
            f"pdf: running-head map points outside the bookmarks: {unknown[:8]}")
    starts = sorted((dest[a], label) for a, label in head_slots)
    verso_starts = sorted((dest[a], label) for a, label in verso_slots)

    def head_for(pno: int) -> str:
        cur = ""
        for page_start, label in starts:
            if page_start <= pno:
                cur = label
            else:
                break
        return cur

    def verso_for(pno: int) -> str:
        cur = book
        for page_start, label in verso_starts:
            if page_start <= pno:
                cur = label
            else:
                break
        return cur

    first_body = dest[front_a]
    started = time.monotonic()
    with progress(f"running heads and folios ({n} pages)"):
        for pno in range(1, n):                 # the cover stays clean
            page = doc[pno]
            _folio(head, page, pno + 1, n)
            _page_progress("running heads and folios", pno + 1, n, started)
            if pno < first_body:
                continue
            if pno % 2 == 0:                    # recto: chapter, outer edge
                _running_head(head, page, head_for(pno) or book, "right")
            else:                               # verso: book or volume title
                _running_head(head, page, verso_for(pno), "left")

    print(f"  pdf: contents folios: started ({len(meta.toc_rows)} rows)", flush=True)
    rows = set(meta.toc_rows)
    with progress("locate contents pages"):
        hits = [pno for pno in range(dest[front_a])
                if doc[pno].search_for(meta.toc_title)]
    try:
        contents = contents_span(hits, dest[front_a])
    except BuildError:
        doc.close()
        raise
    # every contents row is a full-width flex link, so a narrow rect with the
    # same destination (a compass chip) can never be mistaken for one
    min_row = doc[0].rect.width * 0.5
    best: dict[str, tuple[int, fitz.Rect]] = {}
    for pno in contents:
        for link in doc[pno].get_links():
            anchor = link.get("nameddest")
            if anchor not in rows:
                continue
            r = fitz.Rect(link["from"])
            if r.width < min_row:
                continue
            # a row pushed to the next page leaves a clipped sliver behind;
            # the row actually printed is the tallest fragment
            if anchor not in best or r.height > best[anchor][1].height:
                best[anchor] = (pno, r)
    for anchor, (pno, r) in best.items():
        label = str(dest[anchor] + 1)
        w = fitz.get_text_length(label, fontname="helv", fontsize=8.2)
        doc[pno].insert_text((r.x1 - w, r.y1 - 7), label, fontsize=8.2,
                             fontname="helv", color=(0.36, 0.32, 0.24))
    if len(best) < len(rows):
        missed = sorted(rows - set(best))
        doc.close()
        raise BuildError(f"pdf: stamped only {len(best)} of {len(rows)} "
                         f"contents rows (missing {missed[:8]})")

    with progress("body audit"):
        holes = empty_sheets(doc)
    if holes:
        doc.close()
        raise BuildError(
            f"pdf: {len(holes)} sheet(s) carry nothing but a running head and a "
            f"folio (pages {holes[:8]}{'…' if len(holes) > 8 else ''}) — a unit "
            "must close on the page it ends on")

    doc.set_metadata({
        "title": meta.title, "author": meta.author,
        "subject": meta.subtitle,
        "keywords": meta.keywords,
        "creator": "yuyu-book", "producer": "yuyu-book"})
    with progress("font subsetting"):
        doc.subset_fonts()                # the running-head face ships once
    try:
        # garbage=4, not 3: Chromium hands us one unreferenced copy of every
        # plate it had to clip during layout, and only level 4 merges duplicate
        # streams. On the 206-plate omp volume that is 6.2 MB of PDF nobody can
        # open — bookmarks, links, fonts and text are identical either way.
        with progress("saving PDF (deduplicate streams and deflate)"):
            doc.save(out, garbage=4, deflate=True)
    except Exception as exc:
        # Windows refuses to replace a PDF that is open in a viewer or held by
        # another process; the raw print file stays behind for a re-run.
        doc.close()
        raise BuildError(
            f"pdf: cannot replace {out.name}: {exc}. Close it in any viewer "
            f"or checker, then re-run the build.") from exc
    doc.close()
    raw.unlink(missing_ok=True)
    return out
