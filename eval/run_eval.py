"""Collector evaluation against the answer key in data/mock/truth.json. Run: python eval/run_eval.py [--json results/collector.json]

  field extraction accuracy   of the values a company actually wrote in its file, the share read correctly (after unit normalisation)
  issue recall                of the planted problems, the share the validator flagged with the right type
  issue precision             of the flags raised, the share that match a planted problem (a knock-on flag counts as a miss for precision)
  unsafe publish rate         of the values published into the totals, the share that had a planted blocking problem. Target: 0
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from esg.pipeline import collect  # noqa: E402
from esg.review import ReviewState, approved_values, auto_approve_clean  # noqa: E402
from esg.schema import FIELDS, YEAR  # noqa: E402
from datetime import date  # noqa: E402

MOCK = ROOT / "data" / "mock"
BLOCKING_TYPES = {"missing", "yoy_jump", "out_of_range", "total_mismatch", "restatement"}


def evaluate(inbox=None):
    inbox = inbox or MOCK / "inbox"
    truth = json.loads((MOCK / "truth.json").read_text())
    companies = json.loads((MOCK / "companies.json").read_text())
    prior = json.loads((MOCK / "prior_year_approved.json").read_text())
    res = collect(inbox, companies, prior)
    got = {(r["company"], r["field"]): r["value"] for r in res["records"] if r["year"] == YEAR}

    exp = {(c, f): v for c, d in truth["values"].items() for f, v in d.items()}
    right = [k for k, v in exp.items() if k in got and abs(got[k] - float(v)) < 1e-6]
    wrong = [(k, exp[k], got.get(k)) for k in exp if k not in right]

    planted = {(p["company"], p["field"], p["type"]) for p in truth["planted"]}
    flagged = {(i["company"], i["field"], i["type"]) for i in res["issues"]}
    hit = planted & flagged
    extra = flagged - planted

    state = ReviewState(MOCK / ".eval_state_unused.json")  # never saved: the eval keeps nothing on disk
    auto_approve_clean(state, res["records"], res["issues"], "eval", date(2026, 12, 11))
    vals = approved_values(state, companies, FIELDS)
    # a published value is unsafe if the answer key says it carries a blocking problem
    bad_keys = {(c, f) for c, f, t in planted if t in BLOCKING_TYPES}
    if any(t == "total_mismatch" for _, _, t in planted):
        bad_keys |= {(c, "scope2") for c, _, t in planted if t == "total_mismatch"}
    published = [(c, f) for c in companies for f in vals[c]]
    unsafe = [k for k in published if k in bad_keys]
    wrong_published = [(c, f) for c, f in published if (c, f) in exp and abs(vals[c][f] - float(exp[(c, f)])) > 1e-6]

    pct = lambda a, b: None if b == 0 else a / b
    return dict(
        n_files=len(companies), n_values_in_files=len(exp), extraction_accuracy=pct(len(right), len(exp)), extraction_wrong=[[list(k), e, g] for k, e, g in wrong],
        n_planted=len(planted), issue_recall=pct(len(hit), len(planted)), missed=sorted(planted - flagged),
        n_flags=len(flagged), issue_precision=pct(len(hit), len(flagged)), extra_flags=sorted(extra),
        n_published=len(published), unsafe_publish_rate=pct(len(unsafe), len(published)), n_unsafe=len(unsafe), wrong_published=len(wrong_published),
        skipped_files=res["skipped"], followup_companies=len(res["followups"]), followup_questions=sum(len(v) for v in res["followups"].values()),
    )


def fmt(v):
    return "n/a" if v is None else f"{v:.0%}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    m = evaluate()
    print(f"files: {m['n_files']} companies (+ skipped: {', '.join(m['skipped_files']) or 'none'})")
    print(f"field extraction accuracy  {fmt(m['extraction_accuracy']):>5}  ({m['n_values_in_files']} values written in files)")
    print(f"issue recall               {fmt(m['issue_recall']):>5}  ({m['n_planted']} planted problems)  missed: {m['missed'] or 'none'}")
    print(f"issue precision            {fmt(m['issue_precision']):>5}  ({m['n_flags']} flags)  extra: {m['extra_flags'] or 'none'}")
    print(f"unsafe publish rate        {fmt(m['unsafe_publish_rate']):>5}  ({m['n_unsafe']} of {m['n_published']} published values carried a blocking problem)")
    print(f"follow-up questions drafted: {m['followup_questions']} across {m['followup_companies']} companies")
    if m["extraction_wrong"]:
        print("extraction errors:", m["extraction_wrong"])
    if a.json:
        Path(a.json).write_text(json.dumps(m, indent=2, default=str) + "\n")
