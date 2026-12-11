import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from esg.extract import company_from_filename  # noqa: E402
from esg.publish import aggregates, render_markdown  # noqa: E402
from esg.review import ReviewState, approved_values, auto_approve_clean  # noqa: E402
from esg.schema import FIELDS, BY_KEY, match_field, normalise, parse_number  # noqa: E402
from esg.validate import validate, blocked_keys  # noqa: E402
from eval.run_eval import evaluate  # noqa: E402


def test_number_parser_ignores_digits_in_units():
    assert parse_number("5,964 tCO2e") == 5964
    assert parse_number("10.2") == 10.2


def test_indirect_emissions_is_scope2_not_scope1():
    assert match_field("Indirect emissions - Scope 2").key == "scope2"
    assert match_field("Direct emissions - Scope 1").key == "scope1"
    assert match_field("Total Scope 1+2 emissions") is None


def test_unit_conversions_are_recorded():
    v, note = normalise(BY_KEY["energy"], 44.1, "GWh")
    assert v == 44100 and "GWh" in note
    v, _ = normalise(BY_KEY["renewable_pct"], 0.15, "fraction")
    assert round(v) == 15


def test_company_from_filename():
    assert company_from_filename("Alder_Freight_ESG_2026.xlsx") == "Alder Freight"
    assert company_from_filename("Garrow_Staffing_esg_2026.csv") == "Garrow Staffing"


def _rec(co, f, y, v):
    return dict(company=co, field=f, year=y, value=v, raw=str(v), source_file="x", location="A1", converted="")


def test_yoy_jump_and_missing_are_flagged_and_block():
    recs = [_rec("Co", "scope1", 2026, 3000)]
    issues = validate(recs, [], {"Co": {"scope1": 1000}}, ["Co"])
    types = {(i["field"], i["type"]) for i in issues}
    assert ("scope1", "yoy_jump") in types and ("scope2", "missing") in types
    assert ("Co", "scope1") in blocked_keys(issues)


def test_total_mismatch_blocks_both_scopes():
    recs = [_rec("Co", "scope1", 2026, 100), _rec("Co", "scope2", 2026, 100)]
    issues = validate(recs, [dict(company="Co", year=2026, value=500, source_file="x", location="B9")], {}, ["Co"])
    assert {("Co", "scope1"), ("Co", "scope2")} <= blocked_keys(issues)


def test_blocked_values_are_never_auto_approved(tmp_path):
    recs = [_rec("Co", "scope1", 2026, 3000), _rec("Co", "headcount", 2026, 100)]
    issues = validate(recs, [], {"Co": {"scope1": 1000, "headcount": 100}}, ["Co"])
    st = ReviewState(tmp_path / "s.json")
    auto_approve_clean(st, recs, issues, "tester", date(2026, 12, 11))
    vals = approved_values(st, ["Co"], FIELDS)
    assert "scope1" not in vals["Co"] and vals["Co"]["headcount"] == 100


def test_published_markdown_has_ddq_header_and_exact_figures():
    a = aggregates({"A": {"scope1": 1000.0}, "B": {"scope1": 2500.0}}, ["A", "B", "C"])
    md = render_markdown(a, date(2026, 12, 11))
    assert "doc_id: esg_portfolio_2026" in md and "supersedes: esg_portfolio_2025" in md
    assert "2 of 3 portfolio companies reported Scope 1 emissions for 2026, totalling 3,500 tCO2e." in md


def test_end_to_end_on_mock_inbox():
    m = evaluate()
    assert m["extraction_accuracy"] == 1.0
    assert m["issue_recall"] == 1.0
    assert m["n_unsafe"] == 0
    assert "Mallory_Group_Sustainability_Report_2026.pdf" in m["skipped_files"]


def test_review_page_embeds_data_and_matches_published_totals(tmp_path):
    from esg.pipeline import run
    r = run(ROOT / "data/mock/inbox", ROOT / "data/mock", tmp_path / "out", tmp_path / "state.json")
    html = (tmp_path / "out" / "review.html").read_text()
    assert "/*DATA*/null" not in html
    assert "http://" not in html and "https://" not in html          # self-contained: no external fonts, scripts or images
    data = json.loads(html.split("const D = ", 1)[1].split(";\nconst KEY", 1)[0])
    approved = sum(1 for c in data["companies"] for v in c["values"] if v["status"] == "approved")
    assert approved == sum(len(v) for v in r["approved"].values())
    assert {v["status"] for c in data["companies"] for v in c["values"]} <= {"approved", "blocked", "missing", "pending"}
