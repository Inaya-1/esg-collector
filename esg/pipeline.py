"""Glue: extract -> validate -> follow-ups -> review gate -> publish. Plain functions so the CLI, tests and eval share them."""
import json
from datetime import date
from pathlib import Path

from .extract import extract_inbox
from .followup import draft_followups, render_followups
from .publish import publish
from .ui import build as build_ui
from .review import ReviewState, approved_values, auto_approve_clean
from .schema import FIELDS
from .validate import validate


def collect(inbox, companies, prior):
    records, totals, skipped = extract_inbox(inbox)
    issues = validate(records, totals, prior, companies)
    return dict(records=records, totals=totals, skipped=skipped, issues=issues, followups=draft_followups(issues))


def run(inbox, mock_dir, out_dir, state_path, today=date(2026, 12, 11), reviewer="ESG analyst (auto, clean values only)", auto_approve=True):
    mock_dir = Path(mock_dir)
    companies = json.loads((mock_dir / "companies.json").read_text())
    prior = json.loads((mock_dir / "prior_year_approved.json").read_text())
    res = collect(inbox, companies, prior)
    state = ReviewState(state_path)
    if auto_approve:
        auto_approve_clean(state, res["records"], res["issues"], reviewer, today)
    state.save()
    vals = approved_values(state, companies, FIELDS)
    agg = publish(vals, companies, res["records"], state, out_dir, today)
    out = Path(out_dir)
    (out / "issues.json").write_text(json.dumps(res["issues"], indent=2) + "\n")
    (out / "followups.txt").write_text(render_followups(res["followups"]) or "No follow-ups needed.\n")
    build_ui(res, companies, prior, state_path, out / "review.html")
    return dict(res, aggregates=agg, approved=vals, companies=companies)
