#!/usr/bin/env python3
"""
Generate a chaptered French HTML edition of Flore Muguet's thesis from the HAL PDF.

Usage:
    python3 scripts/generate_thesis_html.py

Outputs:
    assets/these/*.jpg   — extracted, web-optimized figures
    fr/these/**/*.html   — landing page + chapter pages
"""

from __future__ import annotations

import html
import io
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import fitz
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
PDF_PATH = ROOT / "assets" / "BURNING.MAN-DPW_These.anthropologie.EPHE.FloreMUGUET_ACTIF.pdf"
ASSETS_DIR = ROOT / "assets" / "these"
OUT_DIR = ROOT / "fr" / "these"
SITE = "https://www.floremuguet.com"
PDF_URL = "/assets/BURNING.MAN-DPW_These.anthropologie.EPHE.FloreMUGUET_ACTIF.pdf"
HAL_URL = "https://hal.science/tel-05682638"
LICENSE = "CC BY-NC-ND 4.0"

THESIS_TITLE = (
    "Construire et déconstruire Burning Man : travail et fête "
    "au sein du Department of Public Works (DPW)"
)
THESIS_TITLE_EN = (
    "Building and Dismantling Burning Man: Work and Festivity "
    "within the Department of Public Works (DPW)"
)

# PDF page indices (0-based). HAL wrapper = 0-1; printed page N ≈ PDF index N+1.
SECTIONS = [
    {
        "slug": "front",
        "title": "Remerciements et conventions",
        "nav_title": "Frontispice",
        "start": 4,
        "end": 7,  # exclusive; skip table des figures
        "description": "Remerciements et conventions d’écriture de la thèse.",
    },
    {
        "slug": "introduction",
        "title": "Introduction",
        "nav_title": "Introduction",
        "start": 12,
        "end": 30,
        "description": "Introduction de la thèse sur le DPW et Burning Man.",
    },
    {
        "slug": "chapitre-1",
        "title": "Chapitre 1 — Les racines de Burning Man",
        "nav_title": "Chapitre 1",
        "start": 30,
        "end": 80,
        "description": "Les racines historiques et culturelles de Burning Man.",
    },
    {
        "slug": "chapitre-2",
        "title": "Chapitre 2 — Appropriation exclusive de l’espace par le DPW",
        "nav_title": "Chapitre 2",
        "start": 80,
        "end": 127,
        "description": "Survey et début du Build : appropriation exclusive de l’espace par le DPW.",
    },
    {
        "slug": "chapitre-3",
        "title": "Chapitre 3 — Appropriation partagée et célébrations collectives du DPW",
        "nav_title": "Chapitre 3",
        "start": 127,
        "end": 162,
        "description": "Célébrations collectives du DPW avant le début de Burning Man.",
    },
    {
        "slug": "chapitre-4",
        "title": "Chapitre 4 — La ritualité burner",
        "nav_title": "Chapitre 4",
        "start": 162,
        "end": 201,
        "description": "Dispositifs ritualisés et recherche intérieure du monde burner.",
    },
    {
        "slug": "chapitre-5",
        "title": "Chapitre 5 — Les dispositifs ritualisés du DPW",
        "nav_title": "Chapitre 5",
        "start": 201,
        "end": 240,
        "description": "Thunderdome, Parade DPW et ritualité propre au collectif.",
    },
    {
        "slug": "chapitre-6",
        "title": "Chapitre 6 — Déconstruction et effacement de Black Rock City",
        "nav_title": "Chapitre 6",
        "start": 240,
        "end": 294,
        "description": "Strike et Playa Restoration : déconstruction et effacement.",
    },
    {
        "slug": "conclusion",
        "title": "Conclusion",
        "nav_title": "Conclusion",
        "start": 294,
        "end": 300,
        "description": "Conclusion de la thèse.",
    },
    {
        "slug": "bibliographie",
        "title": "Bibliographie",
        "nav_title": "Bibliographie",
        "start": 300,
        "end": 312,
        "description": "Bibliographie de la thèse.",
    },
    {
        "slug": "annexes",
        "title": "Annexes",
        "nav_title": "Annexes",
        "start": 312,
        "end": 342,
        "description": "Annexes : impact environnemental, MOOP map, historicité, principes chaotiques.",
    },
    {
        "slug": "resume",
        "title": "Résumé et abstract",
        "nav_title": "Résumé",
        "start": 342,
        "end": 343,
        "description": "Résumé français et abstract anglais de la thèse.",
    },
]

TOC_TREE = [
    ("front", "Remerciements", None),
    ("front", "Conventions d’écriture et photographies", None),
    ("introduction", "Introduction", None),
    ("chapitre-1", "Chapitre 1 — Les racines de Burning Man", [
        "I. Les débuts de Burning Man à Baker Beach (1986-1989)",
        "II. Burning Man se greffe au Zone Trip de la Cacophony Society (1990-1992)",
        "III. Une créativité artistique empreinte de New Age et de performance art, importée du Desert Siteworks (1992-1994)",
        "IV. Une nouvelle influence cacophoniste par la voie des freak bike clubs (1996-1998)",
        "V. Les traits distinctifs de la culture du Department of Public Works (DPW)",
    ]),
    ("chapitre-2", "Chapitre 2 — Appropriation exclusive de l’espace par le DPW (Survey et début du Build)", [
        "I. Du premier piquet à la cantine centrale : la genèse d'une ville éphémère (Survey)",
        "II. Le désert prend vie : l’arrivée de tous les départements du DPW (début du Build)",
    ]),
    ("chapitre-3", "Chapitre 3 — Appropriation partagée : célébrations collectives du DPW", [
        "I. Early Man : brûler les œuvres des départements DPW",
        "II. 4:20 Spire : une fête volontairement chaotique autour du dernier lampadaire à installer",
        "III. Introdus, un écho de l’ancienne Opening Night ?",
        "IV. Bologna Hole Blitz. Amener les vélos communautaires du Ranch à la playa",
    ]),
    ("chapitre-4", "Chapitre 4 — La ritualité burner", [
        "I. Le rituel d’entrée",
        "II. Le Temple",
        "III. L’Emotional Freedom Technique (Tapping)",
        "IV. Le Visionary Art comme dispositif rituel",
    ]),
    ("chapitre-5", "Chapitre 5 — Les dispositifs ritualisés du DPW", [
        "I. Le Thunderdome",
        "II. La DPW Parade",
    ]),
    ("chapitre-6", "Chapitre 6 — Déconstruction (Strike) et effacement (Playa Restoration)", [
        "I. Démantèlement (Strike)",
        "II. Playa Restoration",
    ]),
    ("conclusion", "Conclusion", None),
    ("bibliographie", "Bibliographie", None),
    ("annexes", "Annexes", [
        "Annexe 1 — Impact environnemental de Burning Man sur la playa",
        "Annexe 2 — Playa Restoration : MOOP Map et inspection fédérale du BLM",
        "Annexe 3 — Historicité de Burning Man (1992-1998)",
        "Annexe 4 — Les 12 Chaotic Principles de Gary Warne",
    ]),
    ("resume", "Résumé et abstract", None),
]


@dataclass
class SpanLine:
    text: str
    size: float
    bold: bool
    italic: bool
    x0: float
    y0: float
    y1: float
    is_footnote: bool = False
    is_page_number: bool = False
    is_caption: bool = False
    is_credit: bool = False
    is_paragraph_start: bool = False


@dataclass
class PageImage:
    xref: int
    bbox: tuple[float, float, float, float]
    path: str | None = None
    width: int = 0
    height: int = 0


@dataclass
class Block:
    kind: str  # heading1|heading2|heading3|paragraph|blockquote|figure|footnote|list
    text: str = ""
    level: int = 0
    figure_id: str = ""
    caption: str = ""
    credit: str = ""
    image_path: str = ""
    image_width: int = 0
    image_height: int = 0
    anchor: str = ""
    parts: list[tuple[str, bool, bool]] = field(default_factory=list)  # text, bold, italic


def slugify(text: str) -> str:
    text = text.lower()
    text = (
        text.replace("’", "")
        .replace("'", "")
        .replace("«", "")
        .replace("»", "")
    )
    repl = {
        "à": "a", "â": "a", "ä": "a",
        "é": "e", "è": "e", "ê": "e", "ë": "e",
        "î": "i", "ï": "i",
        "ô": "o", "ö": "o",
        "ù": "u", "û": "u", "ü": "u",
        "ÿ": "y", "ç": "c",
        "œ": "oe", "æ": "ae",
    }
    for a, b in repl.items():
        text = text.replace(a, b)
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-")[:80] or "section"


def normalize_ws(text: str) -> str:
    text = text.replace("\u00a0", " ").replace("\u202f", " ")
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()


def dehyphenate_join(prev: str, nxt: str) -> str:
    if prev.endswith("-") and nxt and nxt[0].islower():
        return prev[:-1] + nxt
    # French thin-space punctuation already normalized
    if prev.endswith(("«", "(", "[", "—", "–")) or nxt.startswith(("»", ")", "]", ",", ".", ";", ":", "!", "?", "…")):
        return prev + nxt
    return prev + " " + nxt


def is_heading2(text: str, size: float, bold: bool) -> bool:
    if not bold or size < 13.0:
        return False
    return bool(re.match(r"^(I{1,3}|IV|V|VI|VII|VIII|IX|X)\.\s+\S", text))


def is_heading3(text: str, size: float, bold: bool) -> bool:
    if not bold or size < 11.5 or size >= 13.5:
        return False
    m = re.match(r"^(\d+)\.\s+(.+)$", text)
    if not m:
        return False
    rest = m.group(2)
    if len(rest) > 120:
        return False
    # Body list items often continue with a second sentence on the same line
    if re.search(r"\.\s+[A-ZÀÂÄÉÈÊËÎÏÔÖÙÛÜŸÇ\"«]", rest):
        return False
    if rest.count(",") >= 2 and len(rest) > 80:
        return False
    # Prefer complete titles
    if not re.search(r"[.!?)]$", rest):
        if re.search(
            r"\b(en|de|des|les|la|le|du|un|une|et|ou|à|aux|pour|par|avec|dans|sur|qui|que|ceux|ces|son|sa)$",
            rest,
            re.I,
        ):
            return False
        if len(rest) > 70:
            return False
    return True


def is_chapter_heading(text: str, size: float, bold: bool) -> bool:
    if not bold or size < 15:
        return False
    upper = text.upper()
    return (
        upper.startswith("CHAPITRE")
        or upper in {
            "INTRODUCTION", "CONCLUSION", "BIBLIOGRAPHIE", "ANNEXES",
            "REMERCIEMENTS", "RÉSUMÉ", "RESUME", "ABSTRACT", "MOTS-CLÉS", "MOTS-CLES",
            "KEYWORDS",
        }
        or upper.startswith("CONVENTIONS")
        or upper.startswith("ANNEXE")
        or upper.startswith("TABLE DES")
    )


def is_caption(text: str, size: float) -> bool:
    return size < 11 and bool(re.match(r"^Figure\s+[A-Z0-9]+\.\d+", text, re.I))


def is_credit(text: str, size: float) -> bool:
    if size >= 11:
        return False
    return bool(re.match(r"^(Photo\s*:|Source\s*:|Sources\s*:|Crédit\s*:|Credits?\s*:)", text, re.I))


def is_footnote_start(text: str, size: float) -> bool:
    return size < 11 and bool(re.match(r"^\d+\s+\S", text))


def extract_and_save_images(doc: fitz.Document, force: bool = False) -> dict[int, dict]:
    """Extract unique images from thesis pages; return xref -> metadata."""
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    existing = sorted(ASSETS_DIR.glob("img-*.jpg"))
    # Fast path: rebuild xref map by re-extracting metadata only when files exist
    # Always map xrefs; only rewrite image files when missing/forced.
    if force or not existing:
        for old in ASSETS_DIR.glob("img-*.jpg"):
            old.unlink()
        for old in ASSETS_DIR.glob("figure-*.jpg"):
            old.unlink()

    saved: dict[int, dict] = {}
    order = 0
    for page_index in range(2, doc.page_count):  # skip HAL cover
        page = doc[page_index]
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in saved:
                continue
            try:
                order += 1
                filename = f"img-{order:03d}.jpg"
                out_path = ASSETS_DIR / filename
                if out_path.exists() and not force:
                    with Image.open(out_path) as im:
                        saved[xref] = {
                            "path": f"/assets/these/{filename}",
                            "width": im.width,
                            "height": im.height,
                            "order": order,
                        }
                    continue

                pix = fitz.Pixmap(doc, xref)
                if pix.n >= 5:
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                img_bytes = pix.tobytes("png")
                im = Image.open(io.BytesIO(img_bytes))
                if im.mode not in ("RGB", "L"):
                    im = im.convert("RGB")
                elif im.mode == "L":
                    im = im.convert("RGB")

                if im.width < 40 or im.height < 40:
                    order -= 1
                    continue
                if min(im.width, im.height) < 30 and max(im.width, im.height) < 120:
                    order -= 1
                    continue

                max_side = 1400
                if max(im.width, im.height) > max_side:
                    im.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)

                im.save(out_path, "JPEG", quality=78, optimize=True)
                saved[xref] = {
                    "path": f"/assets/these/{filename}",
                    "width": im.width,
                    "height": im.height,
                    "order": order,
                }
            except Exception as exc:  # noqa: BLE001
                print(f"warn: failed to extract xref {xref}: {exc}", file=sys.stderr)
                order -= 1
    print(f"Mapped {len(saved)} images → {ASSETS_DIR}")
    return saved


def page_images(page: fitz.Page, saved: dict[int, dict]) -> list[PageImage]:
    result: list[PageImage] = []
    # Image blocks from dict give bboxes in reading order (approx by y)
    raw = []
    for img in page.get_images(full=True):
        xref = img[0]
        if xref not in saved:
            continue
        # Find bbox via image info
        rects = page.get_image_rects(xref)
        bbox = tuple(rects[0]) if rects else (0, 0, 0, 0)
        raw.append(PageImage(
            xref=xref,
            bbox=bbox,
            path=saved[xref]["path"],
            width=saved[xref]["width"],
            height=saved[xref]["height"],
        ))
    raw.sort(key=lambda p: (p.bbox[1], p.bbox[0]))
    return raw


def extract_page_lines(page: fitz.Page) -> list[SpanLine]:
    lines: list[SpanLine] = []
    blocks = page.get_text("dict")["blocks"]
    for block in blocks:
        if block.get("type") != 0:
            continue
        for line in block["lines"]:
            spans = [s for s in line["spans"] if round(s["size"], 1) >= 6.0]
            if not spans:
                continue
            text = normalize_ws("".join(s["text"] for s in spans))
            if not text:
                continue
            letters = sum(ch.isalpha() for ch in text)
            if letters < 2 and len(text) < 8:
                continue
            size = max(round(s["size"], 1) for s in spans)
            bold = any(("Bold" in s["font"]) or (s["flags"] & 16) for s in spans)
            italic = any(("Italic" in s["font"]) or (s["flags"] & 2) for s in spans)
            x0 = line["bbox"][0]
            y0 = line["bbox"][1]
            y1 = line["bbox"][3]
            is_pn = bool(re.fullmatch(r"\d{1,3}", text)) and size < 12
            lines.append(SpanLine(
                text=text,
                size=size,
                bold=bold,
                italic=italic,
                x0=x0,
                y0=y0,
                y1=y1,
                is_page_number=is_pn,
                is_caption=is_caption(text, size),
                is_credit=is_credit(text, size),
                is_footnote=False,
                is_paragraph_start=x0 > 95,
            ))

    cleaned: list[SpanLine] = []
    for ln in lines:
        if ln.is_page_number:
            continue
        if ln.is_caption or ln.is_credit:
            cleaned.append(ln)
            continue
        if ln.size >= 11.5:
            cleaned.append(ln)
            continue
        # size < 11.5: caption/credit continuation, else footnote apparatus
        if cleaned and (cleaned[-1].is_caption or cleaned[-1].is_credit):
            ln.is_caption = cleaned[-1].is_caption
            ln.is_credit = cleaned[-1].is_credit
            cleaned.append(ln)
            continue
        ln.is_footnote = True
        cleaned.append(ln)
    return cleaned


def is_run_in_heading(text: str, size: float, bold: bool) -> bool:
    """Short bold run-in titles like 'Fence Day, 2017.'"""
    if not bold or size < 11.5 or size >= 13.5:
        return False
    if is_heading3(text, size, bold):
        return False
    if len(text) > 70:
        return False
    if "«" in text or "»" in text or "entretien" in text.lower():
        return False
    if text.count(".") > 1:
        return False
    if re.match(r"^(Usage de|Entretiens|MOTS-CLÉS|KEYWORDS|Photo|Source)\b", text, re.I):
        return True
    # Title-like: few words, ends with period, starts with capital, no digits-only lead-in from body
    if text.endswith(".") and 1 <= len(text.split()) <= 8:
        if re.match(r"^[A-ZÀÂÄÉÈÊËÎÏÔÖÙÛÜŸÇ0-9]", text):
            return True
    return False


def merge_wrapped_lines(lines: list[SpanLine]) -> list[list[SpanLine]]:
    """Group consecutive lines of the same kind into logical units."""
    groups: list[list[SpanLine]] = []
    current: list[SpanLine] = []

    def flush() -> None:
        nonlocal current
        if current:
            groups.append(current)
            current = []

    def kind(ln: SpanLine) -> str:
        if ln.is_caption:
            return "caption"
        if ln.is_credit:
            return "credit"
        if ln.is_footnote:
            return "footnote"
        if is_chapter_heading(ln.text, ln.size, ln.bold):
            return "h1"
        if is_heading2(ln.text, ln.size, ln.bold):
            return "h2"
        if is_heading3(ln.text, ln.size, ln.bold):
            return "h3"
        if is_run_in_heading(ln.text, ln.size, ln.bold):
            return "h3"
        return "body"

    def vertical_gap(prev: SpanLine, nxt: SpanLine) -> float:
        return nxt.y0 - prev.y1

    prev_kind = None
    for ln in lines:
        k = kind(ln)
        if current and prev_kind == k:
            gap = vertical_gap(current[-1], ln)
            if k == "body":
                # Normal prose: first-line indent (x > 95) starts a paragraph.
                # Bibliography hanging indent: new entries return to the left margin.
                hanging_new_entry = (
                    ln.x0 < 90
                    and current[-1].x0 > 100
                    and gap < 8
                    and (ln.text[:1].isupper() if ln.text else False)
                )
                if ln.is_paragraph_start or gap > 8 or hanging_new_entry:
                    flush()
                    current = [ln]
                    prev_kind = k
                    continue
                current.append(ln)
                continue
            if k in {"h1", "h2"} and gap > 8:
                flush()
                current = [ln]
                prev_kind = k
                continue
            if k == "footnote" and re.match(r"^\d+\s+\S", ln.text):
                flush()
                current = [ln]
                prev_kind = k
                continue
            if k in {"h1", "h2"}:
                prev_text = " ".join(x.text for x in current)
                if len(prev_text) < 120 and not re.search(r"[.!?]$", prev_text):
                    current.append(ln)
                    continue
                flush()
                current = [ln]
                prev_kind = k
                continue
            current.append(ln)
            continue

        flush()
        current = [ln]
        prev_kind = k
    flush()
    return groups


def postprocess_blocks(blocks: list[Block]) -> list[Block]:
    """Light cleanup: merge obvious mid-sentence splits and uniquify anchors."""
    out: list[Block] = []
    for block in blocks:
        if out and block.kind == "paragraph" and out[-1].kind == "paragraph":
            prev = out[-1].text
            if block.text and block.text[0].islower() and prev and prev[-1] not in ".!?…»:":
                out[-1].text = dehyphenate_join(prev, block.text)
                continue
        # Continue an open quotation into following paragraphs
        if out and out[-1].kind == "blockquote" and block.kind in {"paragraph", "blockquote"}:
            prev = out[-1].text.rstrip()
            if not prev.endswith(("»", '"')):
                out[-1].text = dehyphenate_join(out[-1].text, block.text)
                continue
        if out and block.kind == "blockquote" and out[-1].kind == "blockquote":
            if not out[-1].text.rstrip().endswith(("»", '"')):
                out[-1].text = dehyphenate_join(out[-1].text, block.text)
                continue
        out.append(block)

    seen: dict[str, int] = {}
    for block in out:
        if not block.anchor:
            continue
        base = block.anchor
        n = seen.get(base, 0)
        seen[base] = n + 1
        if n:
            block.anchor = f"{base}-{n + 1}"
    return out


def join_group_text(group: list[SpanLine]) -> str:
    text = group[0].text
    for ln in group[1:]:
        text = dehyphenate_join(text, ln.text)
    return normalize_ws(text)


FIGURE_ID_RE = re.compile(r"^Figure\s+([A-Z0-9]+\.\d+)\.?\s*(.*)$", re.I)


def parse_groups_to_blocks(
    groups: list[list[SpanLine]],
    images: list[PageImage],
    figure_queue: list[PageImage],
) -> list[Block]:
    """Convert line groups to blocks; attach queued images to following captions."""
    blocks: list[Block] = []
    pending_images = list(images)

    def group_kind(group: list[SpanLine]) -> str:
        ln = group[0]
        if ln.is_caption:
            return "caption"
        if ln.is_credit:
            return "credit"
        if ln.is_footnote:
            return "footnote"
        if is_chapter_heading(ln.text, ln.size, ln.bold):
            return "h1"
        if is_heading2(ln.text, ln.size, ln.bold):
            return "h2"
        if is_heading3(ln.text, ln.size, ln.bold) or is_run_in_heading(ln.text, ln.size, ln.bold):
            return "h3"
        return "body"

    i = 0
    while i < len(groups):
        group = groups[i]
        sample = group[0]
        text = join_group_text(group)
        k = group_kind(group)

        if k == "caption":
            m = FIGURE_ID_RE.match(text)
            fig_id = m.group(1) if m else ""
            caption_body = m.group(2).strip() if m else text
            credit = ""
            if i + 1 < len(groups) and groups[i + 1][0].is_credit:
                credit = join_group_text(groups[i + 1])
                i += 1
            img = None
            if pending_images:
                img = pending_images.pop(0)
            elif figure_queue:
                img = figure_queue.pop(0)
            blocks.append(Block(
                kind="figure",
                figure_id=fig_id,
                caption=normalize_ws(f"Figure {fig_id}. {caption_body}" if fig_id else caption_body),
                credit=credit,
                image_path=img.path if img else "",
                image_width=img.width if img else 0,
                image_height=img.height if img else 0,
                anchor=f"figure-{slugify(fig_id)}" if fig_id else "",
            ))
            i += 1
            continue

        if k == "credit":
            blocks.append(Block(kind="paragraph", text=text))
            i += 1
            continue

        if k == "footnote":
            blocks.append(Block(kind="footnote", text=text))
            i += 1
            continue

        if k == "h1":
            blocks.append(Block(kind="heading1", text=text, level=1, anchor=slugify(text)))
            i += 1
            continue

        if k == "h2":
            blocks.append(Block(kind="heading2", text=text, level=2, anchor=slugify(text)))
            i += 1
            continue

        if k == "h3":
            blocks.append(Block(kind="heading3", text=text, level=3, anchor=slugify(text)))
            i += 1
            continue

        if text.startswith("«") or text.startswith('"'):
            blocks.append(Block(kind="blockquote", text=text))
        else:
            blocks.append(Block(kind="paragraph", text=text))
        i += 1

    figure_queue.extend(pending_images)
    return blocks


def extract_section_blocks(doc: fitz.Document, start: int, end: int, saved: dict[int, dict]) -> list[Block]:
    all_blocks: list[Block] = []
    figure_queue: list[PageImage] = []
    for page_index in range(start, end):
        page = doc[page_index]
        lines = extract_page_lines(page)
        groups = merge_wrapped_lines(lines)
        imgs = page_images(page, saved)
        blocks = parse_groups_to_blocks(groups, imgs, figure_queue)
        all_blocks.extend(blocks)
    return postprocess_blocks(all_blocks)


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def linkify(text: str) -> str:
    """Escape text and autolink bare URLs."""
    parts: list[str] = []
    last = 0
    for m in re.finditer(r"https?://[^\s<>\")]+", text):
        parts.append(esc(text[last:m.start()]))
        url = m.group(0).rstrip(".,;:)")
        trailing = m.group(0)[len(url):]
        parts.append(f'<a href="{esc(url)}" target="_blank" rel="noopener noreferrer">{esc(url)}</a>{esc(trailing)}')
        last = m.end()
    parts.append(esc(text[last:]))
    return "".join(parts)


def render_blocks_html(blocks: list[Block]) -> str:
    chunks: list[str] = []
    footnotes: list[Block] = []
    for block in blocks:
        if block.kind == "footnote":
            footnotes.append(block)
            continue
        if block.kind == "heading1":
            chunks.append(f'<h2 id="{esc(block.anchor)}">{esc(block.text)}</h2>')
        elif block.kind == "heading2":
            chunks.append(f'<h3 id="{esc(block.anchor)}">{esc(block.text)}</h3>')
        elif block.kind == "heading3":
            chunks.append(f'<h4 id="{esc(block.anchor)}">{esc(block.text)}</h4>')
        elif block.kind == "blockquote":
            chunks.append(f"<blockquote><p>{linkify(block.text)}</p></blockquote>")
        elif block.kind == "figure":
            caption = esc(block.caption)
            credit = f'<span class="figure-credit">{esc(block.credit)}</span>' if block.credit else ""
            img = ""
            if block.image_path:
                alt = re.sub(r"^Figure\s+[A-Z0-9.]+\.\s*", "", block.caption, flags=re.I)
                alt = alt[:160] if alt else f"Figure {block.figure_id}"
                img = (
                    f'<img src="{esc(block.image_path)}" alt="{esc(alt)}" '
                    f'width="{block.image_width}" height="{block.image_height}" '
                    f'loading="lazy" decoding="async">'
                )
            else:
                img = '<p class="figure-missing">[Figure non extraite — voir le PDF]</p>'
            anchor = f' id="{esc(block.anchor)}"' if block.anchor else ""
            chunks.append(
                f"<figure class=\"thesis-figure\"{anchor}>"
                f"{img}"
                f"<figcaption>{caption}{(' ' + credit) if credit else ''}</figcaption>"
                f"</figure>"
            )
        else:
            chunks.append(f"<p>{linkify(block.text)}</p>")

    if footnotes:
        chunks.append('<section class="thesis-footnotes" aria-label="Notes">')
        chunks.append("<h3>Notes</h3>")
        chunks.append("<ol>")
        for note in footnotes:
            m = re.match(r"^(\d+)\s+(.*)$", note.text, re.S)
            if m:
                chunks.append(f'<li id="note-{esc(m.group(1))}">{linkify(m.group(2))}</li>')
            else:
                chunks.append(f"<li>{linkify(note.text)}</li>")
        chunks.append("</ol>")
        chunks.append("</section>")
    return "\n".join(chunks)


def section_url(slug: str) -> str:
    return f"/fr/these/{slug}/"


def render_shell(
    *,
    title: str,
    description: str,
    canonical: str,
    body_main: str,
    breadcrumb_label: str | None = None,
    prev_link: tuple[str, str] | None = None,
    next_link: tuple[str, str] | None = None,
    json_ld: str = "",
) -> str:
    nav_prev = ""
    nav_next = ""
    if prev_link:
        nav_prev = f'<a class="thesis-pager__link thesis-pager__link--prev" href="{esc(prev_link[0])}">← {esc(prev_link[1])}</a>'
    else:
        nav_prev = "<span></span>"
    if next_link:
        nav_next = f'<a class="thesis-pager__link thesis-pager__link--next" href="{esc(next_link[0])}">{esc(next_link[1])} →</a>'
    else:
        nav_next = "<span></span>"

    crumb = ""
    if breadcrumb_label:
        crumb = f"""
        <nav class="thesis-breadcrumb" aria-label="Fil d’Ariane">
          <ol>
            <li><a href="/fr/">Biographie</a></li>
            <li><a href="/fr/these/">Thèse</a></li>
            <li aria-current="page">{esc(breadcrumb_label)}</li>
          </ol>
        </nav>"""
    else:
        crumb = f"""
        <nav class="thesis-breadcrumb" aria-label="Fil d’Ariane">
          <ol>
            <li><a href="/fr/">Biographie</a></li>
            <li aria-current="page">Thèse</li>
          </ol>
        </nav>"""

    pager = f"""
        <nav class="thesis-pager" aria-label="Navigation entre les parties">
          {nav_prev}
          <a class="thesis-pager__toc" href="/fr/these/">Table des matières</a>
          {nav_next}
        </nav>"""

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(description)}">
  <link rel="canonical" href="{esc(canonical)}">
  <meta name="robots" content="index, follow">

  <meta property="og:type" content="article">
  <meta property="og:url" content="{esc(canonical)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(description)}">
  <meta property="og:image" content="{SITE}/assets/portrait.jpg">
  <meta property="og:site_name" content="Flore Muguet">
  <meta property="og:locale" content="fr_FR">

  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{esc(title)}">
  <meta name="twitter:description" content="{esc(description)}">
  <meta name="twitter:image" content="{SITE}/assets/portrait.jpg">

  <link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500&family=Source+Serif+4:ital,wght@0,400;0,600;1,400&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="/css/styles.css">
  {json_ld}
</head>
<body>
  <div class="site-wrapper site-wrapper--thesis">
    <header class="site-header">
      <div class="container site-header__inner">
        <div class="site-header__top">
          <p class="site-title"><a href="/fr/">Flore Muguet</a></p>
          <nav class="lang-nav" aria-label="Langue">
            <ul class="lang-nav__list">
              <li><a href="/" hreflang="en" lang="en">EN</a></li>
              <li><a href="/fr/" hreflang="fr" lang="fr" aria-current="page">FR</a></li>
            </ul>
          </nav>
        </div>
        <p class="site-email"><a href="mailto:flore(at)muguet.com" rel="noopener noreferrer">flore (at) muguet.com</a></p>
        <ul class="profile-links" aria-label="Profils académiques">
          <li><a href="https://gsrl-cnrs.fr/membres/muguet-flore/" target="_blank" rel="noopener noreferrer">GSRL</a></li>
          <li><a href="https://orcid.org/0009-0000-4965-5233" target="_blank" rel="noopener noreferrer">ORCID</a></li>
          <li><a href="https://ephe-sorbonne.academia.edu/FloreMuguet" target="_blank" rel="noopener noreferrer">Page Academia</a></li>
        </ul>
      </div>
    </header>

    <main class="site-main" id="main-content">
      <div class="container thesis">
        {crumb}
        {body_main}
        {pager}
      </div>
    </main>

    <footer class="site-footer">
      <div class="container">
        <p>&copy; Flore Muguet — thèse sous licence {LICENSE}</p>
      </div>
    </footer>
  </div>
</body>
</html>
"""


def extract_resume_snippets(doc: fitz.Document) -> tuple[str, str]:
    text = doc[342].get_text("text")
    # French abstract between RÉSUMÉ title block and MOTS-CLÉS
    fr = ""
    en = ""
    m = re.search(
        r"RÉSUMÉ\s+Construire et déconstruire Burning Man[^\n]*\n(.*?)MOTS-CLÉS",
        text,
        re.S,
    )
    if m:
        # Skip the title line already consumed; body follows after title lines
        body = m.group(0)
        body = re.sub(r"^RÉSUMÉ\s+", "", body)
        body = re.sub(r"\s*MOTS-CLÉS\s*$", "", body)
        # Remove title lines
        body = re.sub(
            r"^Construire et déconstruire Burning Man.*?(?:\(DPW\))\s*",
            "",
            body,
            flags=re.S,
        )
        fr = normalize_ws(body.replace("\n", " "))

    m2 = re.search(r"ABSTRACT\s+(.*?)(?:KEYWORDS|$)", text, re.S)
    if m2:
        body = m2.group(1)
        body = re.sub(
            r"^Constructing and Deconstructing Burning Man:.*?(?:\(DPW\))\s*",
            "",
            body,
            flags=re.S,
        )
        en = normalize_ws(body.replace("\n", " "))
    return fr, en


def build_landing(doc: fitz.Document) -> str:
    fr_abs, en_abs = extract_resume_snippets(doc)
    toc_items = []
    for slug, title, children in TOC_TREE:
        toc_items.append(f'<li><a href="{section_url(slug)}">{esc(title)}</a>')
        if children:
            toc_items.append("<ul>")
            for child in children:
                toc_items.append(f"<li>{esc(child)}</li>")
            toc_items.append("</ul>")
        toc_items.append("</li>")

    json_ld = f"""
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "Thesis",
    "@id": "{SITE}/fr/these/#thesis",
    "name": {json.dumps(THESIS_TITLE, ensure_ascii=False)},
    "alternateName": {json.dumps(THESIS_TITLE_EN, ensure_ascii=False)},
    "inLanguage": "fr",
    "author": {{
      "@type": "Person",
      "@id": "{SITE}/#person",
      "name": "Flore Muguet",
      "url": "{SITE}/"
    }},
    "datePublished": "2025-12-05",
    "publisher": {{
      "@type": "CollegeOrUniversity",
      "name": "École Pratique des Hautes Études (EPHE)-PSL"
    }},
    "license": "https://creativecommons.org/licenses/by-nc-nd/4.0/",
    "sameAs": ["{HAL_URL}"],
    "url": "{SITE}/fr/these/",
    "encoding": {{
      "@type": "MediaObject",
      "contentUrl": "{SITE}{PDF_URL}",
      "encodingFormat": "application/pdf"
    }}
  }}
  </script>"""

    body = f"""
        <header class="thesis-hero">
          <p class="thesis-kicker">Thèse de doctorat — Anthropologie sociale</p>
          <h1>{esc(THESIS_TITLE)}</h1>
          <p class="thesis-meta">
            Flore Muguet · EPHE-PSL · Soutenue le 5 décembre 2025 ·
            Directeur&nbsp;: Michael Houseman ·
            HAL&nbsp;: <a href="{HAL_URL}" target="_blank" rel="noopener noreferrer">tel-05682638</a>
          </p>
          <p class="thesis-license">
            Publiée sous licence
            <a href="https://creativecommons.org/licenses/by-nc-nd/4.0/" target="_blank" rel="noopener noreferrer">{LICENSE}</a>.
            Édition HTML dérivée du dépôt HAL, pour lecture en ligne. Le PDF reste l’édition de référence.
          </p>
          <div class="thesis-actions">
            <a class="cv-link" href="{PDF_URL}" download>
              <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
                <polyline points="7 10 12 15 17 10"/>
                <line x1="12" y1="15" x2="12" y2="3"/>
              </svg>
              Télécharger le PDF
            </a>
            <a class="cv-link cv-link--secondary" href="{HAL_URL}" target="_blank" rel="noopener noreferrer">Voir sur HAL</a>
          </div>
        </header>

        <section class="thesis-abstract" aria-label="Résumé">
          <h2>Résumé</h2>
          <p>{esc(fr_abs)}</p>
          <h2 lang="en">Abstract</h2>
          <p lang="en">{esc(en_abs)}</p>
        </section>

        <section class="thesis-toc" aria-label="Table des matières">
          <h2>Table des matières</h2>
          <ol class="thesis-toc__list">
            {''.join(toc_items)}
          </ol>
        </section>
"""
    return render_shell(
        title=f"{THESIS_TITLE} — Flore Muguet",
        description="Édition HTML de la thèse de Flore Muguet sur Burning Man et le Department of Public Works (DPW).",
        canonical=f"{SITE}/fr/these/",
        body_main=body,
        breadcrumb_label=None,
        prev_link=None,
        next_link=(section_url("front"), "Remerciements et conventions"),
        json_ld=json_ld,
    )


def build_section_page(
    section: dict,
    blocks: list[Block],
    index: int,
) -> str:
    content = render_blocks_html(blocks)
    # In-page TOC from h2/h3
    toc = []
    for b in blocks:
        if b.kind in {"heading2", "heading3"} and b.anchor:
            cls = "thesis-page-toc__h3" if b.kind == "heading3" else ""
            toc.append(f'<li class="{cls}"><a href="#{esc(b.anchor)}">{esc(b.text)}</a></li>')
    toc_html = ""
    if toc:
        toc_html = f"""
        <nav class="thesis-page-toc" aria-label="Contenu de cette partie">
          <h2>Dans cette partie</h2>
          <ol>{''.join(toc)}</ol>
        </nav>"""

    prev_link = None
    next_link = None
    if index > 0:
        prev = SECTIONS[index - 1]
        prev_link = (section_url(prev["slug"]), prev["nav_title"])
    else:
        prev_link = ("/fr/these/", "Table des matières")
    if index < len(SECTIONS) - 1:
        nxt = SECTIONS[index + 1]
        next_link = (section_url(nxt["slug"]), nxt["nav_title"])

    json_ld = f"""
  <script type="application/ld+json">
  {{
    "@context": "https://schema.org",
    "@type": "Chapter",
    "name": {json.dumps(section["title"], ensure_ascii=False)},
    "isPartOf": {{
      "@type": "Thesis",
      "@id": "{SITE}/fr/these/#thesis",
      "name": {json.dumps(THESIS_TITLE, ensure_ascii=False)}
    }},
    "author": {{
      "@type": "Person",
      "@id": "{SITE}/#person",
      "name": "Flore Muguet"
    }},
    "inLanguage": "fr",
    "url": "{SITE}{section_url(section["slug"])}"
  }}
  </script>"""

    body = f"""
        <header class="thesis-section-header">
          <h1>{esc(section["title"])}</h1>
        </header>
        {toc_html}
        <article class="thesis-content">
          {content}
        </article>
"""
    return render_shell(
        title=f"{section['title']} — Flore Muguet",
        description=section["description"],
        canonical=f"{SITE}{section_url(section['slug'])}",
        body_main=body,
        breadcrumb_label=section["nav_title"],
        prev_link=prev_link,
        next_link=next_link,
        json_ld=json_ld,
    )


def validate_output(section_blocks: dict[str, list[Block]]) -> list[str]:
    issues: list[str] = []
    all_files = list(OUT_DIR.rglob("*.html"))
    if len(all_files) < len(SECTIONS) + 1:
        issues.append(f"Expected ≥{len(SECTIONS)+1} HTML files, found {len(all_files)}")

    figure_count = 0
    missing_images = 0
    anchors: set[str] = set()
    for slug, blocks in section_blocks.items():
        for b in blocks:
            if b.kind == "figure":
                figure_count += 1
                if not b.image_path:
                    missing_images += 1
                elif not (ROOT / b.image_path.lstrip("/")).exists():
                    issues.append(f"Missing image file {b.image_path}")
            if b.anchor:
                key = f"{slug}#{b.anchor}"
                if key in anchors:
                    issues.append(f"Duplicate anchor {key}")
                anchors.add(key)

    print(f"Validation: {figure_count} figures, {missing_images} without images, {len(anchors)} anchors")
    if missing_images > 20:
        issues.append(f"Too many figures without images: {missing_images}")
    return issues


def main() -> int:
    if not PDF_PATH.exists():
        print(f"PDF not found: {PDF_PATH}", file=sys.stderr)
        return 1

    print(f"Opening {PDF_PATH} …")
    doc = fitz.open(PDF_PATH)
    print(f"{doc.page_count} pages")

    saved = extract_and_save_images(doc)

    # Prepare output dirs
    if OUT_DIR.exists():
        for p in OUT_DIR.rglob("*"):
            if p.is_file():
                p.unlink()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    landing = build_landing(doc)
    (OUT_DIR / "index.html").write_text(landing, encoding="utf-8")
    print("Wrote /fr/these/index.html")

    section_blocks: dict[str, list[Block]] = {}
    for i, section in enumerate(SECTIONS):
        print(f"Building {section['slug']} (PDF pages {section['start']+1}–{section['end']}) …")
        blocks = extract_section_blocks(doc, section["start"], section["end"], saved)
        section_blocks[section["slug"]] = blocks
        html_page = build_section_page(section, blocks, i)
        dest_dir = OUT_DIR / section["slug"]
        dest_dir.mkdir(parents=True, exist_ok=True)
        (dest_dir / "index.html").write_text(html_page, encoding="utf-8")
        print(f"  → {len(blocks)} blocks")

    issues = validate_output(section_blocks)
    if issues:
        print("Validation issues:")
        for issue in issues:
            print(" -", issue)
        return 1
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
