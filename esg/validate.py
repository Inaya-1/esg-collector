"""Rule-based checks on extracted records. Each issue has a type, a severity and the evidence a reviewer needs.

blocking issues keep a value out of the published numbers until a human confirms it; info issues are shown but do not block.
"""
from collections import defaultdict

from .schema import BY_KEY, FIELDS, PRIOR_YEAR, YEAR

YOY_LIMIT = 0.5          # flag a change of more than 50% against last year's approved value
RESTATE_LIMIT = 0.05     # flag a prior-year figure that differs from last year's approved value by more than 5%
TOTAL_TOLERANCE = 0.01   # a stated Scope 1+2 total may differ from the sum by 1%
BLOCKING = {"missing", "yoy_jump", "out_of_range", "total_mismatch", "restatement", "unreadable"}


def _issue(company, field, typ, detail, record=None):
    return dict(company=company, field=field, type=typ, severity="blocking" if typ in BLOCKING else "info", detail=detail,
                source_file=(record or {}).get("source_file", ""), location=(record or {}).get("location", ""))


def validate(records, totals, prior, companies):
    """prior: {company: {field: value}} last year's approved values. companies: every company expected in this round."""
    cur = {(r["company"], r["field"]): r for r in records if r["year"] == YEAR}
    last = {(r["company"], r["field"]): r for r in records if r["year"] == PRIOR_YEAR}
    issues = []
    for co in companies:
        for f in FIELDS:
            r = cur.get((co, f.key))
            if r is None:
                issues.append(_issue(co, f.key, "missing", f"No {f.label} value for {YEAR} found in the file."))
                continue
            if r["converted"]:
                issues.append(_issue(co, f.key, "unit_converted", f"Converted {r['raw']} ({r['converted']}).", r))
            if not (f.lo <= r["value"] <= f.hi):
                issues.append(_issue(co, f.key, "out_of_range", f"{f.label} of {r['value']:g} is outside {f.lo:g}-{f.hi:g}.", r))
            p = prior.get(co, {}).get(f.key)
            if f.yoy and p:
                change = (r["value"] - p) / p
                if abs(change) > YOY_LIMIT:
                    issues.append(_issue(co, f.key, "yoy_jump", f"{f.label} moved {change:+.0%} ({p:g} in {PRIOR_YEAR} to {r['value']:g} in {YEAR}).", r))
            q = last.get((co, f.key))
            if q is not None and p and abs(q["value"] - p) / p > RESTATE_LIMIT:
                issues.append(_issue(co, f.key, "restatement", f"The file gives {q['value']:g} for {PRIOR_YEAR}, but last year's approved figure was {p:g}.", q))
    stated = {(t["company"], t["year"]): t for t in totals}
    for (co, year), t in stated.items():
        if year != YEAR:
            continue
        s1, s2 = cur.get((co, "scope1")), cur.get((co, "scope2"))
        if s1 and s2:
            calc = s1["value"] + s2["value"]
            if calc and abs(calc - t["value"]) / calc > TOTAL_TOLERANCE:
                issues.append(_issue(co, "scope1", "total_mismatch", f"Stated Scope 1+2 total {t['value']:g} does not equal Scope 1 + Scope 2 = {calc:g}.", t))
    return issues


def blocked_keys(issues):
    """(company, field) pairs with at least one blocking issue. A total mismatch blocks both scopes."""
    out = set()
    for i in issues:
        if i["severity"] == "blocking":
            out.add((i["company"], i["field"]))
            if i["type"] == "total_mismatch":
                out.add((i["company"], "scope2"))
    return out
