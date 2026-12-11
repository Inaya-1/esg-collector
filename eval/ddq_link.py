"""Does the DDQ Copilot answer ESG questions better once it can read the collector's output?

Same questions, same DDQ code, two document sets: (before) the DDQ's own mock documents, (after) plus the collector's
esg_portfolio_2026.md. Expected figures are recomputed from the ground-truth file, not from the collector's output.
Also re-runs the DDQ's own 30 golden questions on both document sets to check nothing regressed.

Run: python eval/ddq_link.py [--ddq PATH_TO_ddq-copilot] [--json results/ddq_link.json]
Needs the collector's output first: python -m esg.cli run
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from esg.publish import aggregates, _n  # noqa: E402

MOCK = ROOT / "data" / "mock"
BLOCKING = {"missing", "yoy_jump", "out_of_range", "total_mismatch", "restatement"}


def expected_figures():
    truth = json.loads((MOCK / "truth.json").read_text())
    companies = json.loads((MOCK / "companies.json").read_text())
    bad = {(p["company"], p["field"]) for p in truth["planted"] if p["type"] in BLOCKING}
    bad |= {(p["company"], "scope2") for p in truth["planted"] if p["type"] == "total_mismatch"}
    vals = {c: {f: v for f, v in truth["values"][c].items() if (c, f) not in bad} for c in companies}
    return aggregates(vals, companies), len(companies)


def questions():
    a, n = expected_figures()
    s1, s2, hc, rp, bf, pol, inc = (a[k] for k in ("scope1", "scope2", "headcount", "renewable_pct", "board_female_pct", "esg_policy", "incidents"))
    return [
        ("What were the total Scope 1 emissions of the portfolio companies in 2026?", [_n(s1[1])]),
        ("What were the total Scope 2 emissions of the portfolio companies in 2026?", [_n(s2[1])]),
        ("How many portfolio companies reported Scope 1 emissions data for 2026?", [f"{s1[0]} of {n}"]),
        ("What is the average share of renewable energy used across the portfolio companies?", [f"{rp[1]:.0f}%"]),
        ("How many people do the portfolio companies employ in total?", [_n(hc[1])]),
        ("What proportion of portfolio company board seats are held by women?", [f"{bf[1]:.0f}%"]),
        ("How many portfolio companies have a formal ESG policy in place?", [f"{pol[1]} of {pol[0]}"]),
        ("How many ESG incidents did the portfolio companies record in 2026?", [_n(inc[1])]),
    ]


def run(ddq_path, today=None):
    sys.path.insert(0, str(ddq_path))
    from ddq.config import MOCK_DIR, Config
    from ddq.pipeline import answer_question, build_index
    LP = "Northgate Pension Scheme"
    cfg = Config()
    tmp = Path(tempfile.mkdtemp())
    before, after = tmp / "before", tmp / "after"
    shutil.copytree(MOCK_DIR / "docs", before)
    shutil.copytree(MOCK_DIR / "docs", after)
    shutil.copy(ROOT / "out" / "esg_portfolio_2026.md", after)
    golden = json.loads((MOCK_DIR / "golden.json").read_text())
    out = {}
    for label, d in (("before", before), ("after", after)):
        idx = build_index(d, MOCK_DIR / "library.json", LP, cfg)
        rows = []
        for q, must in questions():
            r = answer_question(q, idx)
            correct = r["status"] != "cant_answer" and all(m.lower() in r["answer"].lower() for m in must)
            cited = any(c["source_id"] == "esg_portfolio_2026" and c["verified"] for c in r["citations"])
            rows.append(dict(question=q, must=must, status=r["status"], correct=correct, cites_collector_doc=cited, answer=r["answer"]))
        reg = [answer_question(g["question"], idx)["status"] == g["expected_status"] for g in golden]
        out[label] = dict(rows=rows, ready_and_correct=sum(1 for x in rows if x["status"] == "ready" and x["correct"]),
                          wrong_ready=sum(1 for x in rows if x["status"] == "ready" and not x["correct"]),
                          cant_answer=sum(1 for x in rows if x["status"] == "cant_answer"), n=len(rows),
                          ddq_golden_status_accuracy=sum(reg) / len(reg), ddq_golden_n=len(reg))
    shutil.rmtree(tmp)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ddq", default=os.environ.get("DDQ_PATH", str(Path.home() / "Downloads" / "ddq-copilot")))
    ap.add_argument("--json")
    a = ap.parse_args()
    res = run(Path(a.ddq))
    for label in ("before", "after"):
        r = res[label]
        print(f"\n== {label}: ESG questions ready and correct {r['ready_and_correct']}/{r['n']}, wrong-but-ready {r['wrong_ready']}, can't answer {r['cant_answer']}")
        print(f"   DDQ's own 30 golden questions, status accuracy {r['ddq_golden_status_accuracy']:.0%}")
        for x in r["rows"]:
            mark = "OK " if x["status"] == "ready" and x["correct"] else "-- "
            print(f"   {mark}{x['status']:<13} {x['question']}")
            if label == "after":
                print(f"        expects {x['must']}  ->  {x['answer'][:110]}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, indent=2) + "\n")
