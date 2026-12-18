import os
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

os.makedirs("chain_reaction_case", exist_ok=True)

# 1. BASELINE CASE DATA (Exact figures from Case Brief)
REVENUE_TOTAL = 1150.0  # INR Cr
CHANNELS = {
    "General Trade": {"share": 0.52, "rev": 598.0},
    "Modern Trade": {"share": 0.21, "rev": 242.0},
    "Quick Commerce": {"share": 0.15, "rev": 173.0},
    "Institutional & HoReCa": {"share": 0.12, "rev": 138.0},
}
CATEGORIES = {
    "Curd & Buttermilk": {"rev": 437.0, "waste": 28.0, "pct": 0.065, "shelf_life": "5-10d", "fleet": "Lean/Pre-Dawn EV"},
    "Paneer & Cheese": {"rev": 276.0, "waste": 22.0, "pct": 0.080, "shelf_life": "15-30d", "fleet": "Consolidated Heavy"},
    "Ready-to-Cook": {"rev": 184.0, "waste": 19.0, "pct": 0.105, "shelf_life": "15-45d", "fleet": "Consolidated Heavy"},
    "Bakery": {"rev": 253.0, "waste": 20.0, "pct": 0.079, "shelf_life": "5-7d", "fleet": "Lean/Pre-Dawn EV"},
}
WASTE_TOTAL_FINANCE = 90.0  # 7.8% of 1150
WASTE_PCT_FINANCE = 90.0 / 1150.0
WASTE_PCT_OPS = 0.059
WASTE_TOTAL_OPS = round(1150.0 * WASTE_PCT_OPS, 2)  # 67.85 Cr
CREDIT_NOTE_LAG_GAP = round(WASTE_TOTAL_FINANCE - WASTE_TOTAL_OPS, 2)  # 22.15 Cr

ORIGINS = {
    "Distributor & Retailer Returns": {"share": 0.47, "waste_cr": 90.0 * 0.47, "cut_base": 0.35, "cut_stress": 0.22},
    "Plant Overproduction": {"share": 0.22, "waste_cr": 90.0 * 0.22, "cut_base": 0.40, "cut_stress": 0.28},
    "DC Ageing & Expiry": {"share": 0.18, "waste_cr": 90.0 * 0.18, "cut_base": 0.45, "cut_stress": 0.30},
    "Transit & Cold-Chain Breaches": {"share": 0.13, "waste_cr": 90.0 * 0.13, "cut_base": 0.35, "cut_stress": 0.22},
}

# 2. BUDGET (24 Months Capex + Opex, Guardrail <= 18.0 Cr)
BUDGET_ITEMS = [
    {"item": "AI Engine, MLOps & Glass-Box Co-Pilot", "capex": 2.40, "opex_24m": 1.80},
    {"item": "WhatsApp OCR & Credit-Note Unification", "capex": 0.60, "opex_24m": 0.60},
    {"item": "DC QR Gate-In & 450 BLE Temp-Tags + Twin", "capex": 1.50, "opex_24m": 1.10},
    {"item": "3PL Backhaul & Freshness Transition Pool", "capex": 0.00, "opex_24m": 3.20},
    {"item": "Change Mgmt, Training, PMO & Carbon Audit", "capex": 0.30, "opex_24m": 1.50},
    {"item": "Contingency Reserve (~10%)", "capex": 0.50, "opex_24m": 1.00},
]
TOTAL_CAPEX = sum(x["capex"] for x in BUDGET_ITEMS)
TOTAL_OPEX_24M = sum(x["opex_24m"] for x in BUDGET_ITEMS)
TOTAL_BUDGET_24M = round(TOTAL_CAPEX + TOTAL_OPEX_24M, 2)  # 14.50 Cr

# 3. STEADY-STATE SAVINGS (Base & Stress)
PL_REALIZATION = 0.80  # Conservative P&L cost/credit-note realization vs gross value
base_waste_avoided = sum(v["waste_cr"] * v["cut_base"] for v in ORIGINS.values())
stress_waste_avoided = sum(v["waste_cr"] * v["cut_stress"] for v in ORIGINS.values())

base_waste_pl = base_waste_avoided * PL_REALIZATION
stress_waste_pl = stress_waste_avoided * PL_REALIZATION

FREIGHT_SAVINGS_BASE = 3.50   # Net of 3PL profit share (empty backhauls + bimodal fill)
SLA_PENALTY_AVOIDED_BASE = 1.20  # MT/QC penalty avoidance & fill uplift
TOTAL_PL_BENEFIT_BASE = base_waste_pl + FREIGHT_SAVINGS_BASE + SLA_PENALTY_AVOIDED_BASE

FREIGHT_SAVINGS_STRESS = 1.80
SLA_PENALTY_AVOIDED_STRESS = 0.60
TOTAL_PL_BENEFIT_STRESS = stress_waste_pl + FREIGHT_SAVINGS_STRESS + SLA_PENALTY_AVOIDED_STRESS

# 4. 24-MONTH + 30-MONTH QUARTERLY CASHFLOW & PAYBACK MODEL
# Regional weights: NCR 48%, Jaipur 26%, Ludhiana 26%
# Spend phasing across Q1..Q8 (sums to 14.50 Cr), ongoing Q9..Q10 opex ~ 1.2 Cr/qtr
q_spend = [2.40, 2.30, 2.40, 2.20, 1.60, 1.40, 1.15, 1.05, 1.00, 1.00]
# Maturity curve (% of national steady-state P&L benefit realized in each quarter)
# Q1: NCR 15%, Q2: NCR 55%, Q3: NCR 90%+Jaipur 20%, Q4: NCR 100%+Jaipur 70%,
# Q5: NCR+Jaipur 100%+Ludhiana 35%, Q6: 90% national, Q7-Q10: 100% national
q_maturity = [0.08, 0.26, 0.48, 0.66, 0.82, 0.92, 1.00, 1.00, 1.00, 1.00]

quarters = []
cum_spend = 0.0
cum_base_benefit = 0.0
cum_stress_benefit = 0.0
payback_month_base_total = None
payback_month_stress_total = None

for i in range(10):
    q_num = i + 1
    sp = q_spend[i]
    ben_b = (TOTAL_PL_BENEFIT_BASE / 4.0) * q_maturity[i]
    ben_s = (TOTAL_PL_BENEFIT_STRESS / 4.0) * q_maturity[i]
    prev_net_b = cum_base_benefit - cum_spend
    prev_net_s = cum_stress_benefit - cum_spend
    cum_spend += sp
    cum_base_benefit += ben_b
    cum_stress_benefit += ben_s
    net_b = cum_base_benefit - cum_spend
    net_s = cum_stress_benefit - cum_spend
    # Track cumulative net break-even (where cumulative benefits >= cumulative spend)
    if payback_month_base_total is None and net_b >= 0:
        frac = (-prev_net_b) / (ben_b - sp) if (ben_b - sp) != 0 else 1.0
        payback_month_base_total = round((q_num - 1) * 3 + frac * 3, 1)
    if payback_month_stress_total is None and net_s >= 0:
        frac = (-prev_net_s) / (ben_s - sp) if (ben_s - sp) != 0 else 1.0
        payback_month_stress_total = round((q_num - 1) * 3 + frac * 3, 1)
    quarters.append({
        "quarter": f"Q{q_num}",
        "month_end": q_num * 3,
        "maturity_pct": int(q_maturity[i] * 100),
        "spend_cr": round(sp, 2),
        "benefit_base_cr": round(ben_b, 2),
        "cum_spend_cr": round(cum_spend, 2),
        "cum_benefit_base_cr": round(cum_base_benefit, 2),
        "cum_net_base_cr": round(net_b, 2),
        "cum_benefit_stress_cr": round(cum_stress_benefit, 2),
        "cum_net_stress_cr": round(net_s, 2),
    })

# Also compute payback against full 24-month investment (14.50 Cr)
cum_b_for_145 = 0.0
payback_vs_full_145_base = None
for q in quarters:
    prev = cum_b_for_145
    cum_b_for_145 += q["benefit_base_cr"]
    if payback_vs_full_145_base is None and cum_b_for_145 >= TOTAL_BUDGET_24M:
        frac = (TOTAL_BUDGET_24M - prev) / q["benefit_base_cr"]
        payback_vs_full_145_base = round((q["month_end"] - 3) + frac * 3, 1)

# 5. EMISSIONS INTENSITY MODEL (tCO2e / tonne dispatched)
OUTBOUND_BASE_TCO2E = 62000.0
PLANT_BASE_TCO2E = 48000.0
TOTAL_BASE_TCO2E = OUTBOUND_BASE_TCO2E + PLANT_BASE_TCO2E  # 110,000 tCO2e

# Labeled assumption: blended net price ~ INR 115/kg -> 100,000 t sold + ~8,000 t expired/dispatched = 108,000 t dispatched
DISPATCHED_TONNES_BASE = 108000.0
INTENSITY_BASE = TOTAL_BASE_TCO2E / DISPATCHED_TONNES_BASE  # 1.0185 tCO2e/t

# FY29 Dispatched tonnes: ~3,040t less wasted push + ~1,040t extra fulfilled MT/QC demand -> ~106,000t
DISPATCHED_TONNES_FY29 = 106000.0

CARBON_LEVERS = [
    {"lever": "Empty Return Cut (34%->16% Backhauls)", "scope": "Outbound", "pct_scope": 0.075, "tco2e_saved": 62000 * 0.075},
    {"lever": "Bimodal Consolidation & Dynamic VRP", "scope": "Outbound", "pct_scope": 0.090, "tco2e_saved": 62000 * 0.090},
    {"lever": "Pre-Dawn 40 EVs + Partner CNG LCV Shift", "scope": "Outbound", "pct_scope": 0.045, "tco2e_saved": 62000 * 0.045},
    {"lever": "Plant Overproduction & CIP Rework Cut", "scope": "Plant", "pct_scope": 0.035, "tco2e_saved": 48000 * 0.035},
    {"lever": "Plant Chiller AI & Open-Access Solar PPA", "scope": "Plant", "pct_scope": 0.100, "tco2e_saved": 48000 * 0.100},
]
TOTAL_TCO2E_SAVED = sum(x["tco2e_saved"] for x in CARBON_LEVERS)  # 19,500 tCO2e
FY29_TCO2E = TOTAL_BASE_TCO2E - TOTAL_TCO2E_SAVED  # 90,500 tCO2e
INTENSITY_FY29 = FY29_TCO2E / DISPATCHED_TONNES_FY29  # 0.8538 tCO2e/t
INTENSITY_REDUCTION_PCT = (INTENSITY_BASE - INTENSITY_FY29) / INTENSITY_BASE * 100.0
ABSOLUTE_REDUCTION_PCT = TOTAL_TCO2E_SAVED / TOTAL_BASE_TCO2E * 100.0

summary = {
    "waste_total_finance_cr": WASTE_TOTAL_FINANCE,
    "waste_total_ops_cr": WASTE_TOTAL_OPS,
    "credit_note_lag_gap_cr": CREDIT_NOTE_LAG_GAP,
    "budget_capex_cr": round(TOTAL_CAPEX, 2),
    "budget_opex_24m_cr": round(TOTAL_OPEX_24M, 2),
    "budget_total_24m_cr": TOTAL_BUDGET_24M,
    "budget_buffer_cr": round(18.0 - TOTAL_BUDGET_24M, 2),
    "base_waste_avoided_cr_yr": round(base_waste_avoided, 2),
    "base_new_waste_pct": round((WASTE_TOTAL_FINANCE - base_waste_avoided) / REVENUE_TOTAL * 100, 2),
    "base_total_pl_benefit_cr_yr": round(TOTAL_PL_BENEFIT_BASE, 2),
    "stress_waste_avoided_cr_yr": round(stress_waste_avoided, 2),
    "stress_total_pl_benefit_cr_yr": round(TOTAL_PL_BENEFIT_STRESS, 2),
    "payback_month_cumulative_breakeven_base": payback_month_base_total,
    "payback_month_vs_full_14_5_cr_base": payback_vs_full_145_base,
    "payback_month_cumulative_breakeven_stress": payback_month_stress_total,
    "roi_24m_net_cr": round(quarters[7]["cum_net_base_cr"], 2),
    "roi_30m_net_cr": round(quarters[9]["cum_net_base_cr"], 2),
    "carbon_base_tco2e": TOTAL_BASE_TCO2E,
    "carbon_saved_tco2e": round(TOTAL_TCO2E_SAVED, 0),
    "carbon_fy29_tco2e": round(FY29_TCO2E, 0),
    "intensity_base": round(INTENSITY_BASE, 3),
    "intensity_fy29": round(INTENSITY_FY29, 3),
    "intensity_reduction_pct": round(INTENSITY_REDUCTION_PCT, 1),
    "absolute_reduction_pct": round(ABSOLUTE_REDUCTION_PCT, 1),
    "quarters": quarters,
}

with open("chain_reaction_case/model_summary.json", "w") as f:
    json.dump(summary, f, indent=2)

# Write Excel Workbook
wb = openpyxl.Workbook()
ws1 = wb.active
ws1.title = "Executive Summary"
header_fill = PatternFill("solid", fgColor="0F2942")
header_font = Font(color="FFFFFF", bold=True)

ws1.append(["Harvest Hearth Foods — Scenario A Financial & Carbon Model", "", ""])
ws1["A1"].font = Font(size=14, bold=True, color="0F2942")
ws1.append(["Metric", "Value", "Guardrail / Benchmark"])
for cell in ws1[2]:
    cell.fill = header_fill
    cell.font = header_font

rows_summary = [
    ["24-Month Total Spend (Capex + Opex)", f"₹{TOTAL_BUDGET_24M:.2f} cr", "≤ ₹18.00 cr (₹3.50 cr buffer)"],
    ["Steady-State Wastage Avoided (Gross)", f"₹{base_waste_avoided:.2f} cr/yr (37.9%)", "Baseline ₹90.0 cr (7.8% -> 4.9%)"],
    ["Steady-State P&L Benefit (incl. 80% COGS haircut + Freight + SLA)", f"₹{TOTAL_PL_BENEFIT_BASE:.2f} cr/yr", "Traceable to P&L"],
    ["Cumulative Cash Break-Even (Base)", f"Month {payback_month_base_total}", "≤ 30 months"],
    ["Full ₹14.5 cr Payback Month (Base)", f"Month {payback_vs_full_145_base}", "≤ 30 months"],
    ["Downside Stress Case Break-Even (~25% waste cut)", f"Month {payback_month_stress_total}", "≤ 30 months"],
    ["30-Month Cumulative Net P&L Value", f"₹{quarters[9]['cum_net_base_cr']:.2f} cr", "Positive ROI"],
    ["Baseline Emissions Intensity", f"{INTENSITY_BASE:.3f} tCO2e/t", "110,000 tCO2e / 108,000 t"],
    ["FY29 Emissions Intensity", f"{INTENSITY_FY29:.3f} tCO2e/t", "90,500 tCO2e / 106,000 t"],
    ["Emissions Intensity Reduction", f"{INTENSITY_REDUCTION_PCT:.1f}%", "≥ 15.0% by FY29"],
]
for r in rows_summary:
    ws1.append(r)

ws2 = wb.create_sheet("Quarterly Cashflow")
ws2.append(["Quarter", "Month", "Maturity %", "Spend (Cr)", "Base P&L Benefit (Cr)", "Cum Spend (Cr)", "Cum Benefit Base (Cr)", "Cum Net Base (Cr)", "Cum Net Stress (Cr)"])
for cell in ws2[1]:
    cell.fill = header_fill
    cell.font = header_font
for q in quarters:
    ws2.append([q["quarter"], q["month_end"], q["maturity_pct"], q["spend_cr"], q["benefit_base_cr"], q["cum_spend_cr"], q["cum_benefit_base_cr"], q["cum_net_base_cr"], q["cum_net_stress_cr"]])

ws3 = wb.create_sheet("Carbon & Wastage Breakdown")
ws3.append(["Wastage Origin", "Share", "Baseline (Cr)", "Base Cut %", "Saved Gross (Cr)", "P&L Value (80%)"])
for cell in ws3[1]:
    cell.fill = header_fill
    cell.font = header_font
for k, v in ORIGINS.items():
    saved = v["waste_cr"] * v["cut_base"]
    ws3.append([k, f"{v['share']*100:.0f}%", round(v["waste_cr"], 2), f"{v['cut_base']*100:.0f}%", round(saved, 2), round(saved * PL_REALIZATION, 2)])
ws3.append([])
ws3.append(["Carbon Lever", "Scope", "% of Scope", "tCO2e Saved/yr", "", ""])
for c in CARBON_LEVERS:
    ws3.append([c["lever"], c["scope"], f"{c['pct_scope']*100:.1f}%", round(c["tco2e_saved"], 0)])

for ws in [ws1, ws2, ws3]:
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 28

wb.save("chain_reaction_case/Harvest_Hearth_Financial_Carbon_Model.xlsx")
print(json.dumps(summary, indent=2))
