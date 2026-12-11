"""Command line. Examples:
  python -m esg.cli run                       # collect, validate, auto-approve clean values, publish
  python -m esg.cli approve "Alder Freight" scope1 --reviewer "Jo (ESG lead)"      # confirm a flagged value as reported
  python -m esg.cli approve "Alder Freight" scope1 --value 1450 --reviewer "Jo"    # approve a corrected value the company sent
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from esg.pipeline import run  # noqa: E402
from esg.review import ReviewState  # noqa: E402

TODAY = date(2026, 12, 11)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="esg")
    ap.add_argument("--inbox", default=str(ROOT / "data/mock/inbox"))
    ap.add_argument("--out", default=str(ROOT / "out"))
    ap.add_argument("--state", default=str(ROOT / ".esg_state/review.json"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run")
    a_ = sub.add_parser("approve")
    a_.add_argument("company")
    a_.add_argument("field")
    a_.add_argument("--value", type=float)
    a_.add_argument("--reviewer", required=True)
    a_.add_argument("--note", default="")
    a = ap.parse_args(argv)
    if a.cmd == "approve":
        st = ReviewState(a.state)
        value = a.value
        if value is None:
            from esg.pipeline import collect
            mock = ROOT / "data/mock"
            res = collect(a.inbox, json.loads((mock / "companies.json").read_text()), json.loads((mock / "prior_year_approved.json").read_text()))
            rec = next((r for r in res["records"] if r["company"] == a.company and r["field"] == a.field and r["year"] == 2026), None)
            if rec is None:
                sys.exit("No reported value to confirm; pass --value with the figure the company sent.")
            value = rec["value"]
        st.approve(a.company, a.field, value, a.reviewer, TODAY, a.note)
        st.save()
        print(f"approved {a.company} / {a.field} = {value:g}")
        return
    r = run(a.inbox, ROOT / "data/mock", a.out, a.state, TODAY)
    blocking = [i for i in r["issues"] if i["severity"] == "blocking"]
    print(f"{len(r['records'])} values read from {len(r['companies'])} companies; {len(r['issues'])} issues ({len(blocking)} blocking).")
    print(f"Follow-up questions for {len(r['followups'])} companies -> {a.out}/followups.txt")
    print(f"Published {a.out}/esg_portfolio_2026.md and esg_data.json and review.html (open it in a browser)")
    if r["skipped"]:
        print("Skipped (unsupported format):", ", ".join(r["skipped"]))


if __name__ == "__main__":
    main()
