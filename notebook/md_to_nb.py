"""Convert Gilbreath-Wall.md into a Wolfram notebook, Gilbreath-Wall.nb, ready for Wolfram Community.

Wolfram Community conventions (Staff Picks, Dec 2026): the post title and author line come
from the post itself, so the notebook has no Title or Subtitle cell and no byline. It opens
with a short italic abstract between two rules, then Section cells. A featured image goes in
the post above the embedded notebook, and the .nb is attached for download.

Markdown mapping: "# " is the post title and is skipped; the first "## " line becomes the
italic abstract; "*...*" lines before the first section (bylines, notes) are skipped;
later "## " lines are Section cells. Input cells are plain strings that evaluate as typed.
Image lines are skipped, since the notebook draws its own pictures.
Run with Python 3.10+: python3 md_to_nb.py
"""
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "Gilbreath-Wall.md"
TARGET = HERE / "Gilbreath-Wall.nb"
ORANGE = "RGBColor[0.957, 0.447, 0.188]"
ABSTRACT = ('CellFrame -> {{0, 0}, {1, 1}}, CellFrameColor -> GrayLevel[0.75], '
            'CellFrameMargins -> {{0, 0}, {10, 10}}, CellMargins -> {{66, 10}, {14, 14}}')


def seen_section_text(cells: list[str]) -> bool:
    """True once the first Section cell exists."""
    return any(c.endswith('"Section"]') for c in cells)


def wl_string(text: str) -> str:
    """A Wolfram Language string literal, using only ASCII characters."""
    out = []
    for ch in text:
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif ch == "\n":
            out.append("\\n")
        elif ord(ch) < 128:
            out.append(ch)
        elif ord(ch) <= 0xFFFF:
            out.append("\\:%04x" % ord(ch))
        else:
            out.append("\\|%06x" % ord(ch))
    return '"' + "".join(out) + '"'


INLINE = re.compile(r"\*\*(.+?)\*\*|\*(.+?)\*|`(.+?)`|\[([^\]]+)\]\(([^)]+)\)")


def text_parts(text: str, bold: bool = False) -> list[str]:
    """Inline Markdown (bold, italic, code, links) as a list of text boxes."""
    weight = ', FontWeight -> "Bold"' if bold else ""
    parts, pos = [], 0

    def plain(chunk: str):
        parts.append(f"StyleBox[{wl_string(chunk)}{weight}]" if bold else wl_string(chunk))

    for m in INLINE.finditer(text):
        if m.start() > pos:
            plain(text[pos:m.start()])
        strong, italic, code, label, url = m.groups()
        if strong is not None:
            parts.extend(text_parts(strong, bold=True))
        elif italic is not None:
            parts.append(f"StyleBox[{wl_string(italic)}, FontSlant -> \"Italic\"{weight}]")
        elif code is not None:
            parts.append(f"StyleBox[{wl_string(code)}, \"Code\"]")
        else:
            parts.append(f"ButtonBox[{wl_string(label)}, BaseStyle -> \"Hyperlink\", "
                         f"ButtonData -> {{URL[{wl_string(url)}], None}}]")
        pos = m.end()
    if pos < len(text):
        plain(text[pos:])
    return parts


def text_data(text: str) -> str:
    return "TextData[{" + ", ".join(text_parts(text)) + "}]"


def convert(markdown: str) -> str:
    cells, lines, i = [], markdown.splitlines(), 0
    seen_subtitle = False
    paragraph: list[str] = []

    def flush():
        if paragraph:
            cells.append(f"Cell[{text_data(' '.join(paragraph))}, \"Text\"]")
            paragraph.clear()

    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            flush()
            lang, body = line[3:].strip(), []
            i += 1
            while not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            style = "Input" if lang == "wl" else "Program"
            cells.append(f"Cell[{wl_string(chr(10).join(body))}, \"{style}\"]")
        elif line.startswith("# "):
            flush()  # the post title is set on Community, not in the notebook
        elif line.startswith("## "):
            flush()
            head = line[3:]
            if seen_subtitle or head[:1].isdigit():
                cells.append(f"Cell[{wl_string(head)}, \"Section\"]")
            else:  # the subtitle becomes the italic abstract that opens the post
                cells.append(f"Cell[{text_data(head)}, \"Text\", FontSlant -> \"Italic\", {ABSTRACT}]")
            seen_subtitle = True
        elif line.startswith("- "):
            flush()
            cells.append(f"Cell[{text_data(line[2:])}, \"Item\"]")
        elif line.startswith("> "):
            flush()
            cells.append(f"Cell[{text_data(line[2:])}, \"Text\", CellFrame -> {{{{3, 0}}, {{0, 0}}}}, "
                         f"CellFrameColor -> {ORANGE}, CellFrameMargins -> {{{{12, 8}}, {{6, 6}}}}]")
        elif line.startswith("!["):
            flush()
        elif not seen_section_text(cells) and line.startswith("*") and line.rstrip().endswith("*"):
            flush()  # byline or note before the first section: Community shows the author
        elif line.strip() == "":
            flush()
        else:
            paragraph.append(line.strip())
        i += 1
    flush()
    return ("Notebook[{\n" + ",\n".join(cells) + "\n},\nWindowSize -> {960, 1000},\n"
            "StyleDefinitions -> \"Default.nb\"\n]\n")


if __name__ == "__main__":
    source = SOURCE.read_text(encoding="utf-8")
    source = "\n".join(line for line in source.splitlines()
                       if not line.startswith("*In this Markdown copy"))
    TARGET.write_text(convert(source), encoding="ascii")
    print(f"Wrote {TARGET.name}")
