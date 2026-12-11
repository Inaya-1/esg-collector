"""The standard ESG schema, label synonyms and unit handling. Everything the collector knows is written down here."""
import re
from dataclasses import dataclass

YEAR = 2026
PRIOR_YEAR = 2025


@dataclass(frozen=True)
class Field:
    key: str
    label: str
    unit: str          # canonical unit
    kind: str          # number | percent | bool | count
    synonyms: tuple    # regex fragments matched against a lower-cased source label
    lo: float = 0.0
    hi: float = float("inf")
    yoy: bool = True   # check year-on-year change


FIELDS = [
    Field("scope1", "Scope 1 emissions", "tCO2e", "number", (r"scope\s*1\b", r"\bdirect emissions")),
    Field("scope2", "Scope 2 emissions", "tCO2e", "number", (r"scope\s*2\b", r"indirect emissions")),
    Field("energy", "Total energy consumption", "MWh", "number", (r"energy consumption", r"total energy", r"energy use")),
    Field("renewable_pct", "Renewable energy share", "%", "percent", (r"renewable",), 0, 100),
    Field("headcount", "Headcount", "FTE", "count", (r"headcount", r"employees", r"\bfte\b")),
    Field("board_female_pct", "Female board members", "%", "percent", (r"female", r"women on", r"board gender"), 0, 100),
    Field("esg_policy", "Formal ESG policy in place", "yes/no", "bool", (r"esg policy", r"responsible investment policy", r"sustainability policy"), yoy=False),
    Field("incidents", "ESG incidents", "count", "count", (r"incident",), yoy=False),
]
BY_KEY = {f.key: f for f in FIELDS}
TOTAL_LABEL = re.compile(r"total.*scope\s*1\s*(\+|and|&)\s*(scope\s*)?2|scope\s*1\s*\+\s*(scope\s*)?2", re.I)


def match_field(label: str):
    """Map a company's own wording to a schema field, or None."""
    low = label.lower().strip()
    if TOTAL_LABEL.search(low):
        return None
    for f in FIELDS:
        if any(re.search(p, low) for p in f.synonyms):
            return f
    return None


# unit text -> (canonical unit, multiplier)
_UNITS = {
    "tco2e": ("tCO2e", 1), "t co2e": ("tCO2e", 1), "tonnes co2e": ("tCO2e", 1), "tonnes": ("tCO2e", 1),
    "ktco2e": ("tCO2e", 1000), "kt co2e": ("tCO2e", 1000), "ktonnes co2e": ("tCO2e", 1000),
    "mwh": ("MWh", 1), "gwh": ("MWh", 1000), "kwh": ("MWh", 0.001),
    "%": ("%", 1), "percent": ("%", 1), "pct": ("%", 1), "fraction": ("%", 100), "ratio": ("%", 100),
}


def parse_number(raw) -> float:
    if isinstance(raw, (int, float)):
        return float(raw)
    s = str(raw).strip().replace(",", "").replace(" ", "")
    m = re.match(r"-?\d+(?:\.\d+)?", s)   # first number only: the '2' in 'tCO2e' is not part of the value
    if not m:
        raise ValueError(raw)
    return float(m.group(0))


def parse_bool(raw):
    s = str(raw).strip().lower()
    if s in {"yes", "y", "true", "1"}:
        return True
    if s in {"no", "n", "false", "0"}:
        return False
    return None


def normalise(field: Field, raw, unit_text: str = ""):
    """Return (value, converted_note). value is None if the raw cell cannot be read."""
    if field.kind == "bool":
        b = parse_bool(raw)
        return (None if b is None else float(b)), ""
    try:
        v = parse_number(raw)
    except ValueError:
        return None, ""
    u = (unit_text or "").lower().strip()
    if isinstance(raw, str):  # unit written inside the cell, e.g. "1.2 ktCO2e" or "35%"
        m = re.search(r"[a-z%][a-z0-9% ]*$", raw.strip().lower())
        if m and not u:
            u = m.group(0).strip()
    if u in _UNITS and field.kind in ("number", "percent"):
        canon, mult = _UNITS[u]
        if mult != 1:
            return v * mult, f"{unit_text or u} -> {canon} (x{mult:g})"
    return v, ""
