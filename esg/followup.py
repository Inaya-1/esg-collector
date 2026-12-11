"""Draft the follow-up questions to send to each portfolio company, one email-ready block per company.

Templates only: the wording is fixed so a reviewer can trust it, and every question quotes the evidence.
"""
from collections import defaultdict

from .schema import BY_KEY, PRIOR_YEAR, YEAR

_ASK = {
    "missing": "We could not find {label} for {year} in your file. Please send the figure and its unit, or tell us it does not apply.",
    "yoy_jump": "{detail} Please confirm the figure is correct and tell us what drove the change.",
    "out_of_range": "{detail} Please check and resend the figure.",
    "restatement": "{detail} Please confirm whether {py} was restated and send the reason.",
    "total_mismatch": "{detail} Please confirm which of the three figures is right.",
}


def draft_followups(issues):
    """Returns {company: [question, ...]} for blocking issues only. Info issues (unit conversions) are not worth an email."""
    out = defaultdict(list)
    for i in issues:
        if i["severity"] != "blocking" or i["type"] not in _ASK:
            continue
        f = BY_KEY[i["field"]]
        text = _ASK[i["type"]].format(label=f.label, year=YEAR, py=PRIOR_YEAR, detail=i["detail"])
        where = f" (source: {i['source_file']}, {i['location']})" if i["location"] else ""
        out[i["company"]].append(f"{f.label}: {text}{where}")
    return dict(out)


def render_followups(followups) -> str:
    parts = []
    for co in sorted(followups):
        lines = "\n".join(f"  {n}. {q}" for n, q in enumerate(followups[co], 1))
        parts.append(f"To: {co}\nSubject: {YEAR} ESG data - {len(followups[co])} point(s) to confirm\n\n{lines}\n")
    return "\n".join(parts)
