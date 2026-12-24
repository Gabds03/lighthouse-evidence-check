"""Standalone Lighthouse filing HTML and table-header helpers."""

import re
from datetime import date
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser


class _Lines(HTMLParser):
    """Flattens HTML to lines; table rows keep their cells."""
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "title"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lines, self.buf, self.row, self.cell, self.skip = [], [], None, None, 0

    def flush(self):
        text = " ".join("".join(self.buf).split())
        if text:
            self.lines.append(dict(text=text, cells=None))
        self.buf = []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.skip += 1
        elif tag == "tr":
            self.flush()
            self.row = []
        elif tag in ("td", "th") and self.row is not None:
            self.cell = []
        elif tag in self.BLOCK and self.row is None:
            self.flush()

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.skip = max(0, self.skip - 1)
        elif tag in ("td", "th") and self.row is not None and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            cells = []
            for c in (norm(x) for x in self.row):   # filings split "$", "(.07" and ")" into separate cells: stitch them
                if c == ")" and cells:
                    cells[-1] += ")"
                elif c and c not in ("$", "%", ")"):
                    cells.append(c)
            if cells:
                self.lines.append(dict(text=" | ".join(cells), cells=cells, has_blank=any(not norm(x) for x in self.row)))
            self.row = None
        elif tag in self.BLOCK and self.row is None:
            self.flush()

    def handle_data(self, data):
        if self.skip:
            return
        (self.cell if self.cell is not None else self.buf).append(data)


def lines_of(body):
    parser = _Lines()
    parser.feed(body.decode("utf-8", "replace"))
    parser.flush()
    return parser.lines


ZERO_WIDTH = {0x200B: None, 0x200C: None, 0x200D: None, 0xFEFF: None, 0x2018: "'", 0x2019: "'", 0x201C: '"', 0x201D: '"', 0xA0: " "}


def norm(text):
    """Whitespace, zero-width and quote-style normalisation so a copied quote can be matched against the source."""
    return " ".join(str(text).translate(ZERO_WIDTH).split())


def number(cell):
    """Parse a table cell such as (0.12), -0.12 or $ 1.05. Returns Decimal or None. Python owns all parsing."""
    c = re.sub(r"[\s$€£]", "", cell or "")
    neg = c.startswith("(") or c.startswith("-") or c.startswith("−")
    c = c.strip("()-−").replace(",", "")
    if not re.fullmatch(r"(?:\d+(?:\.\d+)?|\.\d+)", c):
        return None
    try:
        v = Decimal(c)
    except InvalidOperation:
        return None
    return -v if neg else v

QTR = re.compile(r"three[- ]months?|(?:12|13|14|16|twelve|thirteen|fourteen|sixteen)[- ]weeks?|quarter|fourth", re.I)
YTD = re.compile(r"six[- ]months?|nine[- ]months?|twelve[- ]months?|(?:twenty|thirty|forty)[- ]\w+[- ]weeks?|(?:26|28|39|40)[- ]weeks?|52[- ]weeks?|53[- ]weeks?|years? ended|fiscal year", re.I)


def quarter_cell(header, n):
    """Position, among a row's numeric cells, of the current-quarter column, read from the header order (Python decides)."""
    q, y = QTR.search(header), YTD.search(header)
    if q and y and y.start() < q.start():
        if n >= 4 and n % 2 == 0:
            return n // 2, None
        return 0, "The header lists year-to-date columns first and the column could not be confirmed."
    return 0, None


MONTHS = {m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])}
DATE_TOKEN = re.compile(r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s*(\d{1,2})\s*,?\s*(\d{4})", re.I)


def header_dates(lines, i):
    """Column dates from the nearest header above row i that lists at least two dates (in column order)."""
    for j in range(i - 1, max(-1, i - 14), -1):
        found = [date(int(y), MONTHS[m[:3].lower()], int(d)).isoformat() for m, d, y in DATE_TOKEN.findall(lines[j]["text"])
                 if 1 <= int(d) <= 31]
        if len(found) >= 2:
            return found
    return []


def header_years(lines, i):
    """Column years from a bare year row above row i (e.g. '2025 | 2026 | 2025 | 2026'), in column order."""
    for j in range(i - 1, max(-1, i - 14), -1):
        cells = [x.strip() for x in (lines[j]["cells"] or [])]
        ys = [x for x in cells if re.fullmatch(r"20\d\d", x)]
        if len(ys) >= 2 and len(ys) == len(cells):
            return [int(x) for x in ys]
    return []
