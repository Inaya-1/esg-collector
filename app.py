"""Streamlit host for the ESG collector demo. Run: streamlit run app.py
Tabs: the review screen (the real out/review.html, rebuilt on load), the measured results, and the demo video if present."""
import json
import sys
from datetime import date
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from esg.pipeline import run  # noqa: E402

st.set_page_config(page_title="ESG Collector (fictional demo)", page_icon=None, layout="wide")
st.markdown("<style>.block-container{padding-top:1.5rem;max-width:1400px}</style>", unsafe_allow_html=True)
st.title("ESG Collector")
st.caption("Portfolio companies send mixed spreadsheets and emails. This reads them into one schema, flags problems, "
           "and publishes only approved values. **All companies and numbers are fictional.**")


@st.cache_data(show_spinner=False)
def build():
    out = ROOT / "out"
    r = run(ROOT / "data/mock/inbox", ROOT / "data/mock", out, ROOT / ".esg_state/review.json", date(2026, 12, 11))
    return (out / "review.html").read_text(encoding="utf-8"), (out / "esg_portfolio_2026.md").read_text(encoding="utf-8"), len(r["issues"])


html, md, n_issues = build()
t_review, t_results, t_doc, t_video = st.tabs(["Review", "Results", "Published document", "Demo video"])

with t_review:
    st.caption("Confirming a value here is a local preview. The CLI command on each card records the approval for real.")
    components.html(html, height=1000, scrolling=True)

with t_results:
    c = json.loads((ROOT / "results/collector.json").read_text())
    d = json.loads((ROOT / "results/ddq_link.json").read_text())
    a, b, c3, c4 = st.columns(4)
    a.metric("Field extraction accuracy", f"{c['extraction_accuracy']:.0%}", f"{c['n_values_in_files']} values")
    b.metric("Planted problems caught", f"{c['issue_recall']:.0%}", f"{c['n_planted']} planted")
    c3.metric("Blocked values published", f"{c['n_unsafe']} of {c['n_published']}")
    c4.metric("DDQ ESG questions ready and correct", f"{d['after']['ready_and_correct']} of {d['after']['n']}", f"was {d['before']['ready_and_correct']} of {d['before']['n']}", delta_color="normal")
    st.warning("These are scores on data I generated, with checks I wrote. They show the plumbing works, not how it performs on real company files.")
    st.subheader("DDQ Copilot, same questions before and after")
    rows = [dict(question=x["question"], before=x["status"] + (" (wrong)" if x["status"] == "ready" and not x["correct"] else ""),
                 after=y["status"] + (" (correct)" if y["correct"] else " (wrong)"), answer_after=y["answer"][:160])
            for x, y in zip(d["before"]["rows"], d["after"]["rows"])]
    st.dataframe(rows, use_container_width=True, hide_index=True)

with t_doc:
    st.caption("Written in the DDQ Copilot's document format, so it can cite this without any change to its code.")
    st.code(md, language="markdown")

with t_video:
    v = ROOT / "demo-video" / "out" / "demo.mp4"
    if v.exists():
        st.video(str(v))
    else:
        st.info("The demo video has not been rendered yet. See demo-video/README.md.")
