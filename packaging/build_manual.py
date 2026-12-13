#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (c) 2026 J. Lynch. See LICENSE.
"""Builds the user manual PDF from docs/user-manual.md, in the manual's own design: DejaVu type, a running
chapter name and page numbers, chapters on new pages with a short blue bar, contents with dot leaders, note /
tip / caution boxes, tables with a navy header row, and images with captions. The cover is taken from an
earlier manual's PDF, with its version number replaced.

    python3 packaging/build_manual.py docs/user-manual.md --version 26.12.13c --cover old.pdf -o manual.pdf

Needs python3-reportlab and python3-pymupdf (pip: reportlab, pymupdf) and the DejaVu fonts."""
import argparse
import html
import re
import sys
from pathlib import Path

import pymupdf
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.fonts import addMapping
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether, ListFlowable, ListItem,
                                PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

FONTDIR = "/usr/share/fonts/truetype/dejavu/"
for name, file in (("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"), ("DV-I", "DejaVuSans-Oblique.ttf"),
                   ("DV-BI", "DejaVuSans-BoldOblique.ttf"), ("DVM", "DejaVuSansMono.ttf")):
    pdfmetrics.registerFont(TTFont(name, FONTDIR + file))
addMapping("DV", 0, 0, "DV")
addMapping("DV", 1, 0, "DV-B")
addMapping("DV", 0, 1, "DV-I")
addMapping("DV", 1, 1, "DV-BI")

# ---- the design (measured from the 1.2.20 manual) ------------------------------------------------------------
PAGE_W, PAGE_H = 612, 792
LEFT, RIGHT = 64.8, 547.2
WIDTH = RIGHT - LEFT
TOP_RULE, BOTTOM_RULE = PAGE_H - 44.6, 44.6
FRAME_TOP, FRAME_BOTTOM = PAGE_H - 54, 51
BODY = colors.HexColor("#1d2733")
NAVY = colors.HexColor("#173c61")
BLUE = colors.HexColor("#245b91")
GREY = colors.HexColor("#5b6877")
RULE = colors.Color(0.788, 0.827, 0.871)
CODE = colors.HexColor("#7a3d0a")
STRIPE = colors.Color(0.957, 0.969, 0.98)
CALLOUTS = {"NOTE": ("Note:", BLUE, colors.Color(0.918, 0.949, 0.98)),
            "TIP": ("Tip:", colors.HexColor("#1b8a5a"), colors.Color(0.918, 0.965, 0.937)),
            "CAUTION": ("Caution:", colors.HexColor("#bd6b23"), colors.Color(0.992, 0.945, 0.902)),
            "WARNING": ("Warning:", colors.HexColor("#bd6b23"), colors.Color(0.992, 0.945, 0.902)),
            "IMPORTANT": ("Important:", BLUE, colors.Color(0.918, 0.949, 0.98))}

S = {
    "body": ParagraphStyle("body", fontName="DV", fontSize=9.6, leading=14, textColor=BODY, spaceAfter=6),
    "h2": ParagraphStyle("h2", fontName="DV-B", fontSize=21, leading=25, textColor=NAVY),
    "h3": ParagraphStyle("h3", fontName="DV-B", fontSize=13.5, leading=17, textColor=BLUE, spaceBefore=12,
                         spaceAfter=6),
    "h4": ParagraphStyle("h4", fontName="DV-B", fontSize=11, leading=14, textColor=BODY, spaceBefore=8,
                         spaceAfter=4),
    "call": ParagraphStyle("call", fontName="DV", fontSize=9.2, leading=13.4, textColor=BODY),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=8.6, leading=11.6, textColor=BODY),
    "head": ParagraphStyle("head", fontName="DV-B", fontSize=8.6, leading=11.6, textColor=colors.white),
    "caption": ParagraphStyle("caption", fontName="DV-I", fontSize=8.5, leading=11, textColor=GREY,
                              alignment=TA_CENTER, spaceBefore=4, spaceAfter=10),
    "toc1": ParagraphStyle("toc1", fontName="DV-B", fontSize=10.2, leading=14, textColor=NAVY, spaceBefore=12,
                           spaceAfter=4),
    "toc2": ParagraphStyle("toc2", fontName="DV", fontSize=8.8, leading=12, textColor=BODY, leftIndent=16,
                           spaceAfter=4),
}


# ---- Markdown, inline --------------------------------------------------------------------------------------
def inline(text, size=None):
    """**bold**, *italic*, `code` and [links](…) → ReportLab markup."""
    out, i = [], 0
    for m in re.finditer(r"`([^`]+)`", text):
        out.append(("t", text[i:m.start()]))
        out.append(("c", m.group(1)))
        i = m.end()
    out.append(("t", text[i:]))
    parts = []
    for kind, chunk in out:
        if kind == "c":
            parts.append(f'<font name="DVM" color="#7a3d0a">{html.escape(chunk, quote=False)}</font>')
            continue
        chunk = html.escape(chunk, quote=False)
        chunk = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", lambda m: f'<a href="{m.group(2)}" color="#245b91">{m.group(1)}</a>'
                       if m.group(2).startswith("http") else m.group(1), chunk)
        chunk = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", chunk)
        chunk = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", chunk)
        parts.append(chunk)
    return "".join(parts)


def para(text, style="body"):
    return Paragraph(inline(text), S[style] if isinstance(style, str) else style)


# ---- page furniture ------------------------------------------------------------------------------------------
class Heading(Paragraph):
    """A heading the contents and the running header know about."""

    def __init__(self, text, level, style):
        super().__init__(inline(text), style)
        self.title, self.level = re.sub(r"[*`]", "", text), level


class ChapterTitle(Flowable):
    """Chapter title (21 pt), a short blue bar and a thin rule under it."""

    def __init__(self, text, level=1, in_contents=True):
        super().__init__()
        self.title, self.level, self.in_contents = text, level, in_contents
        self.p = Paragraph(inline(text), S["h2"])

    def wrap(self, aw, ah):
        _w, h = self.p.wrap(aw - 12, ah)
        self.h = h
        return aw, h + 22

    def draw(self):
        c = self.canv
        self.p.drawOn(c, 6, 22)
        c.setStrokeColor(BLUE)
        c.setLineWidth(2)
        c.line(6, 12, 52, 12)
        c.setStrokeColor(RULE)
        c.setLineWidth(0.6)
        c.line(56, 12, WIDTH - 6, 12)


class Callout(Flowable):
    """A note, tip or caution: a tinted box with a coloured bar on the left."""

    def __init__(self, kind, text):
        super().__init__()
        label, self.colour, self.fill = CALLOUTS.get(kind, CALLOUTS["NOTE"])
        hexcol = "#%02x%02x%02x" % tuple(int(v * 255) for v in self.colour.rgb())
        self.p = Paragraph(f'<b><font color="{hexcol}">{label}</font></b> ' + inline(text), S["call"])

    def wrap(self, aw, ah):
        _w, h = self.p.wrap(aw - 20, ah)
        self.h = h + 22
        return aw, self.h + 12

    def split(self, aw, ah):
        return []

    def draw(self):
        c = self.canv
        y = 6
        c.setFillColor(self.fill)
        c.rect(0, y, WIDTH, self.h, stroke=0, fill=1)
        c.setStrokeColor(self.colour)
        c.setLineWidth(3)
        c.line(0, y, 0, y + self.h)
        self.p.drawOn(c, 10, y + 11)


class Manual(BaseDocTemplate):
    def __init__(self, path, version, title, **kw):
        super().__init__(path, pagesize=(PAGE_W, PAGE_H), leftMargin=LEFT, rightMargin=PAGE_W - RIGHT,
                         topMargin=PAGE_H - FRAME_TOP, bottomMargin=FRAME_BOTTOM, title=title, **kw)
        self.version, self.chapter, self.headings = version, "Contents", []
        frame = Frame(LEFT, FRAME_BOTTOM, WIDTH, FRAME_TOP - FRAME_BOTTOM, leftPadding=0, rightPadding=0,
                      topPadding=0, bottomPadding=0, id="body")
        # drawn when the page is finished, so the header names the chapter that is on it
        self.addPageTemplates([PageTemplate(id="page", frames=[frame], onPageEnd=self.furniture)])

    def furniture(self, c, doc):
        c.saveState()
        c.setFont("DV", 7.8)
        c.setFillColor(GREY)
        c.drawString(LEFT, PAGE_H - 40.5, self.chapter)
        c.drawRightString(RIGHT, PAGE_H - 40.5, f"SDS100 Monitor User Manual • v{self.version}")
        c.setStrokeColor(RULE)
        c.setLineWidth(0.5)
        c.line(LEFT, TOP_RULE, RIGHT, TOP_RULE)
        c.line(LEFT, BOTTOM_RULE, RIGHT, BOTTOM_RULE)
        c.setFont("DV", 8.4)
        c.setFillColor(BODY)
        c.drawCentredString(PAGE_W / 2, 29.5, str(doc.page + 1))          # the cover is page 1
        c.restoreState()

    def beforeDocument(self):
        self.headings, self.chapter = [], "Contents"                    # each layout pass starts afresh

    def afterFlowable(self, f):
        if isinstance(f, ChapterTitle):
            self.chapter = f.title                                       # the header of this page onwards
        level = None
        if isinstance(f, ChapterTitle) and f.in_contents:
            level, title = 0, f.title
        elif isinstance(f, Heading) and f.level <= 1:
            level, title = f.level, f.title
        elif isinstance(f, Heading) and f.level == 2:
            self.headings.append((3, f.title, self.page + 1))
        if level is None:
            return
        key = f"h{len(self.headings)}"
        self.canv.bookmarkPage(key)
        self.headings.append((level + 1, title, self.page + 1))
        self.notify("TOCEntry", (level, html.escape(title, quote=False), self.page + 1, key))


# ---- Markdown, blocks ----------------------------------------------------------------------------------------
def indent_of(line):
    return len(line) - len(line.lstrip(" "))


def parse_blocks(lines, base):
    """Markdown lines → flowables."""
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1
            continue
        if s.startswith("#### "):
            out.append(Heading(s[5:], 3, S["h4"]))
            i += 1
        elif s.startswith("### "):
            out.append(Heading(s[4:], 1, S["h3"]))
            i += 1
        elif s.startswith("> [!"):
            kind = re.match(r"> \[!(\w+)\]", s).group(1).upper()
            body = []
            i += 1
            while i < len(lines) and lines[i].strip().startswith(">"):
                body.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(Spacer(1, 2))
            out.append(Callout(kind, " ".join(b for b in body if b)))
        elif s.startswith(">"):
            body = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                body.append(lines[i].strip()[1:].strip())
                i += 1
            out.append(Callout("NOTE", " ".join(body)))
        elif s.startswith("!["):
            m = re.match(r"!\[([^\]]*)\]\(([^)]+)\)", s)
            out.append(image(base / m.group(2), m.group(1)))
            i += 1
        elif s.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            out.extend(table(rows))
        elif re.match(r"(-|\*|\d+\.) ", s):
            items, i = list_items(lines, i)
            out.append(make_list(items, base))
        else:
            text = [s]
            i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"(#{2,4} |> |!\[|\||(-|\*|\d+\.) )",
                                                                       lines[i].strip()):
                text.append(lines[i].strip())
                i += 1
            out.append(para(" ".join(text)))
    return out


def list_items(lines, i):
    """One list (all its items at one level): [(marker, [lines of the item])], next line index."""
    first = lines[i]
    level = indent_of(first)
    ordered = bool(re.match(r"\s*\d+\. ", first))
    items = []
    while i < len(lines):
        line = lines[i]
        m = re.match(r"(\s*)(-|\*|\d+\.) (.*)", line)
        if m and indent_of(line) == level and bool(re.match(r"\d+\.", m.group(2))) == ordered:
            content_indent = len(m.group(1)) + len(m.group(2)) + 1
            body = [m.group(3)]
            i += 1
            while i < len(lines):
                nxt = lines[i]
                if not nxt.strip():
                    j = i + 1
                    while j < len(lines) and not lines[j].strip():
                        j += 1
                    if j < len(lines) and indent_of(lines[j]) >= content_indent:
                        body.append("")
                        i += 1
                        continue
                    break
                if indent_of(nxt) >= content_indent or (indent_of(nxt) > level and not re.match(
                        r"\s*(-|\*|\d+\.) ", nxt)):
                    body.append(nxt[min(content_indent, indent_of(nxt)):])
                    i += 1
                    continue
                if re.match(r"\s*(-|\*|\d+\.) ", nxt) and indent_of(nxt) > level:
                    body.append(nxt[min(content_indent, indent_of(nxt)):])
                    i += 1
                    continue
                break
            items.append((m.group(2), body))
            continue
        break
    return items, i


def make_list(items, base):
    ordered = items[0][0][0].isdigit()
    flow = []
    for marker, body in items:
        # the first paragraph of an item runs on from its marker; the rest are blocks of their own
        parts = parse_blocks(body, base)
        flow.append(ListItem(parts or [para("")], value=int(marker[:-1]) if ordered else None, spaceAfter=2))
    if ordered:
        return ListFlowable(flow, bulletType="1", bulletFormat="%s.", bulletFontName="DV-B", bulletFontSize=9.4,
                            bulletColor=BLUE, leftIndent=18, bulletDedent=18, spaceAfter=4)
    return ListFlowable(flow, bulletType="bullet", start="•", bulletFontName="DV", bulletFontSize=9.6,
                        bulletColor=BLUE, leftIndent=12, bulletDedent=12, spaceAfter=4)


def table(rows):
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    cells = [r for r in cells if not all(re.fullmatch(r":?-{2,}:?", c) for c in r if c)]
    head, body = cells[0], cells[1:]
    n = len(head)
    longest = [max(len(re.sub(r"[*`]", "", r[k])) if k < len(r) else 0 for r in cells) for k in range(n)]
    if n == 2:
        first = min(0.45, max(0.22, longest[0] / max(1, sum(longest)) * 1.15))
        widths = [WIDTH * first, WIDTH * (1 - first)]
    else:
        total = sum(min(x, 60) for x in longest) or 1
        widths = [WIDTH * min(x, 60) / total for x in longest]
    data = [[Paragraph(inline(c), S["head"]) for c in head]]
    data += [[Paragraph(inline(r[k] if k < len(r) else ""), S["cell"]) for k in range(n)] for r in body]
    t = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    style = [("BACKGROUND", (0, 0), (-1, 0), BLUE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
             ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
             ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE)]
    for r in range(2, len(data), 2):
        style.append(("BACKGROUND", (0, r), (-1, r), STRIPE))
    t.setStyle(TableStyle(style))
    return [KeepTogether([Spacer(1, 4), t, Spacer(1, 10)])] if len(data) <= 6 else [Spacer(1, 4), t, Spacer(1, 10)]


def image(path, caption):
    if not path.exists():
        return para(f"*[missing image: {path.name}]*")
    img = Image(str(path))
    scale = min(WIDTH / img.imageWidth, 430 / img.imageHeight, 1.0 if img.imageWidth < WIDTH * 0.6 else 99)
    img.drawWidth, img.drawHeight = img.imageWidth * scale, img.imageHeight * scale
    if img.drawWidth > WIDTH:
        img.drawHeight *= WIDTH / img.drawWidth
        img.drawWidth = WIDTH
    parts = [Spacer(1, 4), img]
    if caption:
        parts.append(Paragraph(inline(caption), S["caption"]))
    return KeepTogether(parts)


def chapters(md):
    """The manual's chapters: [(title, [lines])], skipping what's above the first chapter (GitHub only)."""
    lines = md.splitlines()
    out, current = [], None
    for line in lines:
        if line.startswith("## "):
            current = (line[3:].strip(), [])
            out.append(current)
        elif current is not None:
            current[1].append(line)
    return out


def build(md_path, out_path, version, cover, subject):
    md_path = Path(md_path)
    base = md_path.parent
    body_pdf = Path(out_path).with_suffix(".body.pdf")
    doc = Manual(str(body_pdf), version, "SDS100 Monitor User Manual", author="J. Lynch", subject=subject,
                 creator="SDS100 Monitor documentation (packaging/build_manual.py)")
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"], S["toc2"]]
    toc.dotsMinLevel = 0
    story = [ChapterTitle("Contents", in_contents=False), Spacer(1, 6), toc]
    for title, lines in chapters(md_path.read_text(encoding="utf-8")):
        story += [PageBreak(), ChapterTitle(title), Spacer(1, 10)]
        story += parse_blocks(lines, base)
    doc.multiBuild(story)
    # the cover (from an earlier manual, version replaced) + the pages just built
    out = pymupdf.open()
    if cover:
        old = pymupdf.open(cover)
        out.insert_pdf(old, from_page=0, to_page=0)
        replace_version(out[0], version)
    body = pymupdf.open(str(body_pdf))
    out.insert_pdf(body)
    out.set_toc([(lvl, title, page) for lvl, title, page in doc.headings if lvl <= 3])
    out.set_metadata({"title": "SDS100 Monitor User Manual", "author": "J. Lynch", "subject": subject,
                      "creator": "SDS100 Monitor documentation", "producer": "ReportLab, PyMuPDF"})
    out.save(out_path, garbage=3, deflate=True)
    body_pdf.unlink()
    return len(out)


def replace_version(page, version):
    """The cover's version number: everything after 'Version' on that line out, the new number in, in the
    same font, size and colour as the old one."""
    spans = [s for b in page.get_text("rawdict")["blocks"] for l in b.get("lines", []) for s in l["spans"]]
    label = next((s for s in spans if "".join(c["c"] for c in s["chars"]).strip().startswith("Version")), None)
    if label is None:
        raise SystemExit("cover: no 'Version' line")
    y = label["origin"][1]
    word = [c for c in label["chars"] if not c["c"].isspace()][:7]          # "Version"
    after = [c for s in spans if abs(s["origin"][1] - y) <= 2 for c in s["chars"]
             if c["bbox"][0] >= word[-1]["bbox"][2] + 1 and not c["c"].isspace()]
    if not after:
        raise SystemExit("cover: no version number on the 'Version' line")
    first = min(after, key=lambda c: c["bbox"][0])
    style = next(s for s in spans if first in s["chars"])
    r = pymupdf.Rect(first["bbox"])
    for c in after:
        r |= pymupdf.Rect(c["bbox"])
    page.add_redact_annot(pymupdf.Rect(r.x0 - 0.2, r.y0 + 0.5, r.x1 + 0.5, r.y1 - 0.5), fill=False)
    page.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
    font = style["font"].split("+")[-1]
    file = "DejaVuSans-Bold.ttf" if "Bold" in font or font.startswith("DV1") else "DejaVuSans.ttf"
    c = style["color"]
    page.insert_text(first["origin"], version, fontsize=style["size"], fontname="DVcover", fontfile=FONTDIR + file,
                     color=((c >> 16 & 255) / 255, (c >> 8 & 255) / 255, (c & 255) / 255))
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("markdown")
    ap.add_argument("--version", required=True)
    ap.add_argument("--cover", help="an earlier manual PDF whose first page is the cover")
    ap.add_argument("--subject", default=None)
    ap.add_argument("-o", "--output", required=True)
    a = ap.parse_args(argv)
    pages = build(a.markdown, a.output, a.version, a.cover, a.subject or f"SDS100 Monitor {a.version}")
    print(f"{a.output}: {pages} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
