"""The human gate. Only values a person has approved (or that pass with no blocking issue and are auto-approved by a
named reviewer) leave this module. State lives in a JSON file; every decision is logged with who and when."""
import json
from datetime import date
from pathlib import Path

from .schema import YEAR
from .validate import blocked_keys


def _key(company, field):
    return f"{company}|{field}|{YEAR}"


class ReviewState:
    def __init__(self, path):
        self.path = Path(path)
        self.d = json.loads(self.path.read_text()) if self.path.exists() else {}

    def save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(self.d, indent=2, sort_keys=True) + "\n")

    def approve(self, company, field, value, reviewer, today, note=""):
        self.d[_key(company, field)] = dict(status="approved", value=value, by=reviewer, at=today.isoformat(), note=note)

    def reject(self, company, field, reviewer, today, note=""):
        self.d[_key(company, field)] = dict(status="rejected", value=None, by=reviewer, at=today.isoformat(), note=note)

    def get(self, company, field):
        return self.d.get(_key(company, field))


def auto_approve_clean(state, records, issues, reviewer, today):
    """Approve every current-year value with no blocking issue. Anything blocked stays pending until a person decides."""
    blocked = blocked_keys(issues)
    n = 0
    for r in records:
        k = (r["company"], r["field"])
        if r["year"] == YEAR and k not in blocked and state.get(*k) is None:
            state.approve(*k, r["value"], reviewer, today, note="no blocking issues")
            n += 1
    return n


def approved_values(state, companies, fields):
    """{company: {field: value}} for approved values only."""
    out = {c: {} for c in companies}
    for c in companies:
        for f in fields:
            e = state.get(c, f.key)
            if e and e["status"] == "approved":
                out[c][f.key] = e["value"]
    return out
