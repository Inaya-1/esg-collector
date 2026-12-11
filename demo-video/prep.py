"""Collect the real numbers for the video from the collector's own outputs. Nothing here is typed by hand."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
inbox = sorted(p.name for p in (ROOT / "data/mock/inbox").iterdir())
issues = json.loads((ROOT / "out/issues.json").read_text())
c = json.loads((ROOT / "results/collector.json").read_text())
d = json.loads((ROOT / "results/ddq_link.json").read_text())
page = (ROOT / "out/review.html").read_text()
D = json.loads(page.split("const D = ", 1)[1].split(";\nconst KEY", 1)[0])
scope1_total = sum(v["value"] for co in D["companies"] for v in co["values"] if v["key"] == "scope1" and v["status"] == "approved")
calder = next(v["value"] for co in D["companies"] if co["name"] == "Calder Logistics" for v in co["values"] if v["key"] == "scope1")
n_vals = sum(len(co["values"]) for co in D["companies"])
n_app = sum(1 for co in D["companies"] for v in co["values"] if v["status"] == "approved")
out = dict(
    files=inbox, n_issues=len(issues), n_blocking=sum(i["severity"] == "blocking" for i in issues), n_values_read=c["n_values_in_files"] + 0,
    n_followups=c["followup_questions"], n_follow_companies=c["followup_companies"], n_values=n_vals, n_approved=n_app,
    scope1_total=scope1_total, calder_scope1=calder, scope1_after=scope1_total + calder,
    extraction=c["extraction_accuracy"], recall=c["issue_recall"], n_planted=c["n_planted"], unsafe=c["n_unsafe"], n_published=c["n_published"],
    ddq_before=d["before"], ddq_after=d["after"],
)
(Path(__file__).parent / "src/data.json").write_text(json.dumps(out, indent=1))
shutil.copy(ROOT / "out/review.html", Path(__file__).parent / "public/review.html")
print("ok", {k: v for k, v in out.items() if not isinstance(v, (list, dict))})
