"""Read a company's file (xlsx, csv or pasted-email text) into standard records, keeping where each value came from.

A record: company, field, year, value (canonical unit), raw, source_file, location, converted.
Total rows ("Total Scope 1+2") are captured separately so the validator can cross-check them.
"""
import csv
import re
from pathlib import Path

from .schema import PRIOR_YEAR, TOTAL_LABEL, YEAR, normalise, match_field, parse_number


def _rec(company, f, year, value, raw, src, loc, conv):
    return dict(company=company, field=f.key, year=year, value=value, raw=str(raw), source_file=src, location=loc, converted=conv)


def _add(out, company, label, unit, cells, src, loc_fn):
    """cells: {year: raw}. Adds one record per readable year; returns the matched field."""
    f = match_field(label)
    if f is None:
        return None
    unit = unit or _unit_from_label(label)
    for year, (raw, loc) in cells.items():
        if raw in (None, "", "n/a", "N/A", "-"):
            continue
        v, conv = normalise(f, raw, unit)
        if v is not None:
            out.append(_rec(company, f, year, v, raw, src, loc, conv))
    return f


def _unit_from_label(label):
    m = re.search(r"\(([^)]+)\)", label)
    return m.group(1) if m else ""


def _year_of(h):
    m = re.search(r"(20\d\d)", str(h))
    return int(m.group(1)) if m else None


def extract_xlsx(path, company):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    ws = wb.worksheets[0]
    src, out, totals = Path(path).name, [], []
    rows = list(ws.iter_rows())
    # find the header row: the first row that has a year in some cell or a 'metric'-like first cell
    hdr_i = next((i for i, r in enumerate(rows) if sum(_year_of(c.value) is not None for c in r) >= 1 or str(r[0].value or "").lower() in ("metric", "year")), None)
    if hdr_i is None:
        return out, totals
    hdr = rows[hdr_i]
    year_cols = {c.column - 1: _year_of(c.value) for c in hdr if _year_of(c.value)}
    unit_col = next((c.column - 1 for c in hdr if str(c.value or "").strip().lower() == "unit"), None)
    if year_cols:  # long layout: one metric per row, one column per year
        for r in rows[hdr_i + 1:]:
            label = r[0].value
            if not label:
                continue
            unit = str(r[unit_col].value or "") if unit_col is not None else ""
            cells = {y: (r[ci].value, f"{ws.title}!{r[ci].coordinate}") for ci, y in year_cols.items()}
            if TOTAL_LABEL.search(str(label)):
                for y, (raw, loc) in cells.items():
                    if raw not in (None, ""):
                        totals.append(dict(company=company, year=y, value=parse_number(raw), source_file=src, location=loc))
                continue
            _add(out, company, str(label), unit, cells, src, None)
    else:  # wide layout: metrics as column headers, one row per year
        fields = {c.column - 1: str(c.value) for c in hdr if c.value}
        for r in rows[hdr_i + 1:]:
            year = _year_of(r[0].value)
            if not year:
                continue
            for ci, label in fields.items():
                if ci == 0:
                    continue
                cell = r[ci]
                if TOTAL_LABEL.search(label):
                    if cell.value not in (None, ""):
                        totals.append(dict(company=company, year=year, value=parse_number(cell.value), source_file=src, location=f"{ws.title}!{cell.coordinate}"))
                    continue
                _add(out, company, label, "", {year: (cell.value, f"{ws.title}!{cell.coordinate}")}, src, None)
    return out, totals


def extract_csv(path, company):
    src, out, totals = Path(path).name, [], []
    with open(path, newline="", encoding="utf-8") as fh:
        lines = [ln for ln in fh if not ln.startswith("#")]   # '#' lines are comments (the fictional-data marker)
        for n, row in enumerate(csv.DictReader(lines), start=2):
            row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
            label, year = row.get("metric", ""), _year_of(row.get("year", ""))
            if not label or not year:
                continue
            loc = f"line {n}"
            if TOTAL_LABEL.search(label):
                totals.append(dict(company=company, year=year, value=parse_number(row["value"]), source_file=src, location=loc))
                continue
            _add(out, company, label, row.get("unit", ""), {year: (row.get("value"), loc)}, src, None)
    return out, totals


_LINE = re.compile(r"^\s*[-*•]?\s*(?P<label>[A-Za-z][^:]{2,60}?):\s*(?P<cur>[^()]+?)\s*(?:\((?:FY)?(?P<py>20\d\d):\s*(?P<prev>[^)]+)\))?\s*$")


def extract_text(path, company):
    """Pasted email or letter: lines like 'Scope 1 emissions: 1,234 tCO2e (2025: 1,100 tCO2e)'."""
    src, out, totals = Path(path).name, [], []
    for n, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), start=1):
        m = _LINE.match(line)
        if not m:
            continue
        label = m["label"]
        if TOTAL_LABEL.search(label):
            totals.append(dict(company=company, year=YEAR, value=parse_number(m["cur"]), source_file=src, location=f"line {n}"))
            continue
        cells = {YEAR: (m["cur"].strip(), f"line {n}")}
        if m["prev"]:
            cells[int(m["py"])] = (m["prev"].strip(), f"line {n}")
        _add(out, company, label, "", cells, src, None)
    return out, totals


READERS = {".xlsx": extract_xlsx, ".csv": extract_csv, ".txt": extract_text}


def company_from_filename(path) -> str:
    stem = Path(path).stem
    stem = re.sub(r"[_-]+(esg[_-]*)?(fy)?20\d\d.*$", "", stem, flags=re.I)
    stem = re.sub(r"[_-]+esg$", "", stem, flags=re.I)
    return re.sub(r"[_-]+", " ", stem).strip().title()


def extract_inbox(inbox):
    """Read every supported file in a folder. Returns (records, totals, skipped). Unsupported files are listed, never guessed."""
    records, totals, skipped = [], [], []
    for p in sorted(Path(inbox).iterdir()):
        reader = READERS.get(p.suffix.lower())
        if p.name.startswith(".") or p.is_dir():
            continue
        if reader is None:
            skipped.append(p.name)
            continue
        r, t = reader(p, company_from_filename(p))
        records += r
        totals += t
    return records, totals, skipped
