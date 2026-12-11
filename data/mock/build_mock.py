"""Generate the fictional inbox: 12 portfolio companies sending ESG data in four different layouts, with planted errors.

Writes data/mock/inbox/*, companies.json, prior_year_approved.json and truth.json (the answer key used by the eval).
Run: python data/mock/build_mock.py
"""
import csv
import json
import random
import shutil
from pathlib import Path

from openpyxl import Workbook

HERE = Path(__file__).resolve().parent
INBOX = HERE / "inbox"
MARK = "FICTIONAL DATA - generated for a demo project, not real company data."
Y, PY = 2026, 2025
FIELDS = ["scope1", "scope2", "energy", "renewable_pct", "headcount", "board_female_pct", "esg_policy", "incidents"]

COMPANIES = ["Alder Freight", "Birchfield Dental", "Calder Logistics", "Dunmore Health", "Elmstead Software", "Fenwick Labs",
             "Garrow Staffing", "Hartley Care", "Ironbridge Services", "Juniper Clinics", "Kestrel Compliance", "Lowther Facilities"]
LAYOUT = ["A"] * 3 + ["B"] * 3 + ["C"] * 3 + ["D"] * 3  # A long xlsx, B wide xlsx, C csv, D pasted email text

# Each company writes labels its own way.
LABELS = {
    "scope1": ["Scope 1 emissions", "Scope 1 (direct emissions)", "Direct emissions - Scope 1"],
    "scope2": ["Scope 2 emissions", "Scope 2 (indirect emissions)", "Indirect emissions - Scope 2"],
    "energy": ["Total energy consumption", "Energy use", "Total energy used"],
    "renewable_pct": ["Renewable energy share", "Share of renewable electricity", "Renewable %"],
    "headcount": ["Headcount", "Number of employees", "Employees (FTE)"],
    "board_female_pct": ["Female board members", "Women on board", "Board gender diversity - female"],
    "esg_policy": ["ESG policy in place", "Formal sustainability policy", "Responsible investment policy adopted"],
    "incidents": ["ESG incidents", "Number of ESG incidents", "Reportable incidents"],
}
UNITS = {"scope1": "tCO2e", "scope2": "tCO2e", "energy": "MWh", "renewable_pct": "%", "headcount": "FTE", "board_female_pct": "%", "esg_policy": "yes/no", "incidents": "count"}

# index -> list of (field, type, parameter). The answer key for the validator.
PLANTED = {
    0: [("scope1", "total_mismatch", None)],
    1: [("energy", "unit_converted", "GWh")],
    2: [("scope1", "yoy_jump", 2.6)],
    3: [("esg_policy", "missing", None)],
    4: [("renewable_pct", "out_of_range", 135)],
    5: [("scope2", "restatement", 1.2)],
    6: [("headcount", "yoy_jump", 0.4)],
    7: [("scope2", "unit_converted", "ktCO2e"), ("incidents", "missing", None)],
    8: [("renewable_pct", "unit_converted", "fraction")],
    9: [("board_female_pct", "missing", None)],
    10: [],
    11: [("scope1", "missing", None), ("scope2", "missing", None)],
}


def mark_xlsx(wb):
    wb.create_sheet("FICTIONAL")["A1"] = MARK
    wb.properties.description = MARK


def base_values(rng):
    s1 = rng.randint(800, 9000)
    return dict(scope1=s1, scope2=round(s1 * rng.uniform(0.4, 1.6)), energy=rng.randint(4000, 60000), renewable_pct=rng.randint(10, 70),
                headcount=rng.randint(150, 2500), board_female_pct=rng.randint(10, 45), esg_policy=rng.choice([1, 1, 1, 0]), incidents=rng.choice([0, 0, 1, 2, 3]))


def build():
    rng = random.Random(7)
    if INBOX.exists():
        shutil.rmtree(INBOX)
    INBOX.mkdir(parents=True)
    prior, truth, planted_out = {}, {}, []
    for i, co in enumerate(COMPANIES):
        prior_vals = base_values(rng)
        cur = {k: (v if k in ("esg_policy", "incidents") else round(v * rng.uniform(0.92, 1.1))) for k, v in prior_vals.items()}
        cur["board_female_pct"] = min(100, cur["board_female_pct"])
        cur["renewable_pct"] = min(95, cur["renewable_pct"])
        prior[co] = {k: v for k, v in prior_vals.items()}
        file_cur, file_prior = dict(cur), dict(prior_vals)  # what is written in the file
        written_unit, drop, stated_total = {}, set(), None
        for field, typ, p in PLANTED[i]:
            if typ == "missing":
                drop.add(field)
            elif typ == "yoy_jump":
                cur[field] = file_cur[field] = round(prior_vals[field] * p)
            elif typ == "out_of_range":
                cur[field] = file_cur[field] = p
            elif typ == "restatement":
                file_prior[field] = round(prior_vals[field] * p)
            elif typ == "unit_converted":
                written_unit[field] = p
            elif typ == "total_mismatch":
                stated_total = cur["scope1"] + cur["scope2"] + 1800
            planted_out.append(dict(company=co, field=field, type=typ))
        if stated_total is None and LAYOUT[i] == "A":
            stated_total = cur["scope1"] + cur["scope2"]  # a correct total, to check there are no false alarms

        def cell(field, year):
            v = (file_cur if year == Y else file_prior)[field]
            u = written_unit.get(field)
            if u == "ktCO2e":
                return v / 1000, "ktCO2e"
            if u == "GWh":
                return v / 1000, "GWh"
            if u == "fraction":
                return v / 100, "fraction"
            if field == "esg_policy":
                return ("Yes" if v else "No"), "yes/no"
            return v, UNITS[field]

        keep = [f for f in FIELDS if f not in drop]
        lab = {f: LABELS[f][i % 3] for f in FIELDS}
        fn = co.replace(" ", "_")
        if LAYOUT[i] == "A":
            wb = Workbook(); ws = wb.active; ws.title = "ESG KPIs"
            ws["A1"] = f"{co} - ESG data return"; ws["A2"] = "Please complete all rows"
            ws.append([]); ws.append(["Metric", "Unit", f"FY{Y}", f"FY{PY}"])
            for f in keep:
                (c26, u), (c25, _) = cell(f, Y), cell(f, PY)
                ws.append([lab[f], u, c26, c25])
            ws.append(["Total Scope 1+2 emissions", "tCO2e", stated_total, file_prior["scope1"] + file_prior["scope2"]])
            mark_xlsx(wb)
            wb.save(INBOX / f"{fn}_ESG_{Y}.xlsx")
        elif LAYOUT[i] == "B":
            wb = Workbook(); ws = wb.active; ws.title = "Data"
            ws.append(["Year"] + [f"{lab[f]} ({cell(f, Y)[1]})" for f in keep])
            for year in (PY, Y):
                ws.append([year] + [cell(f, year)[0] for f in keep])
            mark_xlsx(wb)
            wb.save(INBOX / f"{fn}_ESG_{Y}.xlsx")
        elif LAYOUT[i] == "C":
            with open(INBOX / f"{fn}_esg_{Y}.csv", "w", newline="") as fh:
                fh.write(f"# {MARK}\n"); w = csv.writer(fh); w.writerow(["metric", "value", "unit", "year"])
                for year in (Y, PY):
                    for f in keep:
                        v, u = cell(f, year)
                        w.writerow([lab[f], v, u, year])
        else:
            lines = [MARK, "", f"Hi team, please find our {Y} ESG numbers below.", ""]
            for f in keep:
                (c26, u), (c25, _) = cell(f, Y), cell(f, PY)
                fmt = lambda v, u_: f"{v:,}" if isinstance(v, int) else f"{v}"
                if f == "esg_policy":
                    lines.append(f"- {lab[f]}: {c26} ({PY}: {c25})")
                else:
                    lines.append(f"- {lab[f]}: {fmt(c26, u)} {u} ({PY}: {fmt(c25, u)} {u})")
            lines += ["", "Kind regards", f"Finance team, {co}"]
            (INBOX / f"{fn}_ESG_{Y}.txt").write_text("\n".join(lines) + "\n")
        truth[co] = {f: cur[f] for f in keep}
    # one report in a format the collector does not read yet, so the skipped-file path is exercised
    (INBOX / "Mallory_Group_Sustainability_Report_2026.pdf").write_bytes(b"%PDF-1.4 placeholder, not parsed in v1. " + MARK.encode() + b"\n")
    (HERE / "companies.json").write_text(json.dumps(COMPANIES, indent=2) + "\n")
    (HERE / "prior_year_approved.json").write_text(json.dumps(prior, indent=2) + "\n")
    (HERE / "truth.json").write_text(json.dumps(dict(values=truth, planted=planted_out), indent=2) + "\n")
    print(f"wrote {len(COMPANIES)} company files, {len(planted_out)} planted issues")


if __name__ == "__main__":
    build()
