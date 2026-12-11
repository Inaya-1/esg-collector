"""Build out/review.html: one self-contained page (no network, no external fonts) for working through flagged values.

The page cannot write the review log itself, so confirming a value in the page is a local preview (kept in the browser);
each card shows the exact CLI command that records the approval for real.
"""
import json
from pathlib import Path

from .followup import draft_followups
from .review import ReviewState
from .schema import FIELDS, PRIOR_YEAR, YEAR
from .validate import blocked_keys

TEMPLATE = Path(__file__).with_name("ui_template.html")


def build_data(res, companies, prior, state):
    issues = res["issues"]
    blocked = blocked_keys(issues)
    by_key = {}
    for i in issues:
        by_key.setdefault((i["company"], i["field"]), []).append(i)
        if i["type"] == "total_mismatch":
            by_key.setdefault((i["company"], "scope2"), []).append(dict(i, detail="Part of the Scope 1+2 total mismatch: " + i["detail"]))
    cur = {(r["company"], r["field"]): r for r in res["records"] if r["year"] == YEAR}
    out = []
    for co in companies:
        vals = []
        for f in FIELDS:
            r, e = cur.get((co, f.key)), state.get(co, f.key)
            if e and e["status"] == "approved":
                status, value = "approved", e["value"]
            elif r is None:
                status, value = "missing", None
            elif (co, f.key) in blocked:
                status, value = "blocked", r["value"]
            else:
                status, value = "pending", r["value"]
            vals.append(dict(key=f.key, label=f.label, unit=f.unit, kind=f.kind, value=value, prior=prior.get(co, {}).get(f.key),
                             source=(r or {}).get("source_file", ""), loc=(r or {}).get("location", ""), status=status,
                             issues=[dict(type=i["type"], severity=i["severity"], detail=i["detail"]) for i in by_key.get((co, f.key), [])]))
        out.append(dict(name=co, values=vals))
    return dict(year=YEAR, prior_year=PRIOR_YEAR, companies=out, followups=res["followups"], skipped=res["skipped"], total_companies=len(companies))


def build(res, companies, prior, state_path, out_path):
    data = build_data(res, companies, prior, ReviewState(state_path))
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", json.dumps(data).replace("</", "<\\/"))
    Path(out_path).write_text(html, encoding="utf-8")
    return data
