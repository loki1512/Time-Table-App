import json
import os

with open("chain_reaction_case/model_summary.json") as f:
    M = json.load(f)

CSS = """
@page {
  size: 1280px 720px;
  margin: 0;
}
* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
  -webkit-print-color-adjust: exact !important;
  print-color-adjust: exact !important;
}
body {
  font-family: 'Segoe UI', Inter, Arial, sans-serif;
  background: #e5e9f0;
  color: #102a43;
}
.slide {
  width: 1280px;
  height: 720px;
  background: #f8fafc;
  position: relative;
  overflow: hidden;
  page-break-after: always;
  break-after: page;
  display: flex;
  flex-direction: column;
}
.slide:last-child {
  page-break-after: auto;
  break-after: auto;
}
/* Header Bar */
.hdr {
  height: 62px;
  background: #0b1f3a;
  color: #ffffff;
  padding: 0 32px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  border-bottom: 4px solid #00a896;
  flex-shrink: 0;
}
.hdr-left {
  display: flex;
  flex-direction: column;
}
.hdr-kicker {
  font-size: 10px;
  letter-spacing: 1.4px;
  text-transform: uppercase;
  color: #5ce1e6;
  font-weight: 700;
}
.hdr-title {
  font-size: 20px;
  font-weight: 700;
  line-height: 1.15;
}
.hdr-tag {
  background: rgba(255,255,255,0.12);
  border: 1px solid rgba(92,225,230,0.4);
  color: #e2e8f0;
  padding: 4px 12px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
}
/* Action Title Strip */
.action-bar {
  background: #eef4f8;
  border-bottom: 1px solid #cbd5e1;
  padding: 8px 32px;
  font-size: 13.5px;
  font-weight: 600;
  color: #0f2942;
  flex-shrink: 0;
}
.action-bar span { color: #007f73; font-weight: 700; }
/* Body Grid */
.body {
  flex: 1;
  padding: 16px 30px 14px 30px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  overflow: hidden;
}
.row { display: flex; gap: 14px; }
.col { display: flex; flex-direction: column; gap: 10px; }
.f1 { flex: 1; }
.f12 { flex: 1.2; }
.f13 { flex: 1.3; }
.f15 { flex: 1.5; }
.f2 { flex: 2; }
/* Cards */
.card {
  background: #ffffff;
  border: 1px solid #d9e2ec;
  border-radius: 8px;
  padding: 12px 14px;
  box-shadow: 0 1px 3px rgba(15,41,66,0.05);
}
.card-navy {
  background: #0b1f3a;
  color: #ffffff;
  border-radius: 8px;
  padding: 12px 14px;
}
.card-teal {
  background: #e6f7f5;
  border: 1.5px solid #00a896;
  border-radius: 8px;
  padding: 11px 14px;
}
.card-amber {
  background: #fff7ed;
  border: 1.5px solid #f4a261;
  border-radius: 8px;
  padding: 11px 14px;
}
.card-red {
  background: #fef2f2;
  border: 1.5px solid #ef4444;
  border-radius: 8px;
  padding: 11px 14px;
}
.ctitle {
  font-size: 12.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.6px;
  color: #0b1f3a;
  margin-bottom: 7px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.card-navy .ctitle { color: #5ce1e6; }
.badge {
  font-size: 10px;
  padding: 2px 7px;
  border-radius: 4px;
  font-weight: 700;
  text-transform: uppercase;
}
.b-teal { background: #00a896; color: #fff; }
.b-amber { background: #f4a261; color: #0b1f3a; }
.b-navy { background: #0b1f3a; color: #fff; }
.b-red { background: #dc2626; color: #fff; }
.b-green { background: #16a34a; color: #fff; }
/* KPI Strip */
.kpi-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.kpi {
  background: #ffffff;
  border: 1px solid #d9e2ec;
  border-top: 4px solid #00a896;
  border-radius: 8px;
  padding: 10px 14px;
}
.kpi.amber { border-top-color: #f4a261; }
.kpi.navy { border-top-color: #0b1f3a; }
.kpi-val { font-size: 24px; font-weight: 800; color: #0b1f3a; line-height: 1.1; }
.kpi-lbl { font-size: 11px; font-weight: 700; color: #486581; margin-top: 3px; }
.kpi-sub { font-size: 10px; color: #007f73; font-weight: 600; margin-top: 2px; }
/* Tables */
table { width: 100%; border-collapse: collapse; font-size: 11px; }
th {
  background: #0b1f3a;
  color: #ffffff;
  text-align: left;
  padding: 5px 8px;
  font-weight: 700;
  font-size: 10.5px;
}
td {
  padding: 5px 8px;
  border-bottom: 1px solid #e2e8f0;
  vertical-align: top;
  line-height: 1.28;
}
tr:nth-child(even) td { background: #f8fafc; }
.num { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; white-space: nowrap; }
/* Lists */
ul.tight { list-style: none; display: flex; flex-direction: column; gap: 5px; }
ul.tight li {
  font-size: 11.5px;
  line-height: 1.32;
  padding-left: 14px;
  position: relative;
}
ul.tight li::before {
  content: "▸";
  position: absolute;
  left: 0;
  color: #00a896;
  font-weight: 800;
}
.card-navy ul.tight li::before { color: #f4a261; }
/* Footer */
.ftr {
  height: 24px;
  padding: 0 30px;
  background: #f1f5f9;
  border-top: 1px solid #cbd5e1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 9.5px;
  color: #64748b;
  flex-shrink: 0;
}
/* Cover Slide */
.cover {
  background: linear-gradient(135deg, #07162b 0%, #0b2545 58%, #0f355e 100%);
  color: #ffffff;
  padding: 46px 56px 36px 56px;
  justify-content: space-between;
}
.pill {
  display: inline-block;
  background: #f4a261;
  color: #0b1f3a;
  font-weight: 800;
  font-size: 11.5px;
  padding: 5px 14px;
  border-radius: 999px;
  letter-spacing: 0.8px;
  text-transform: uppercase;
}
.cover-h1 {
  font-size: 42px;
  font-weight: 800;
  line-height: 1.12;
  margin-top: 18px;
  max-width: 920px;
}
.cover-h1 span { color: #5ce1e6; }
.cover-sub {
  font-size: 17px;
  color: #cbd5e1;
  margin-top: 14px;
  max-width: 820px;
  line-height: 1.4;
}
.cover-kpis {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 16px;
  margin-top: 24px;
}
.ckpi {
  background: rgba(255,255,255,0.08);
  border: 1px solid rgba(92,225,230,0.35);
  border-top: 4px solid #00a896;
  border-radius: 10px;
  padding: 14px 16px;
}
.ckpi.amb { border-top-color: #f4a261; }
.ckpi-v { font-size: 28px; font-weight: 800; color: #ffffff; }
.ckpi-l { font-size: 12px; color: #5ce1e6; font-weight: 700; margin-top: 4px; }
.ckpi-s { font-size: 11px; color: #cbd5e1; margin-top: 3px; }
.small-note { font-size: 10px; color: #64748b; }
"""

def footer(slide_num, source_note="Source: Harvest Hearth Case Brief Exhibits 1-4; Labeled Scenario A Financial & Carbon Model"):
    return f'<div class="ftr"><span>HARVEST HEARTH FOODS | CHAIN REACTION ROUND 2 (BLUE YONDER PANEL)</span><span>{source_note}</span><span>Slide {slide_num} / 10</span></div>'

# SVG 1: Slide 3 Wastage Category + Origin
def svg_waste_charts():
    # Left: Category wastage bars, Right: Origin horizontal bars
    cats = [
        ("Curd & Buttermilk (5-10d)", 437, 28, 6.5, "#00a896"),
        ("Paneer & Cheese (15-30d)", 276, 22, 8.0, "#0b1f3a"),
        ("Bakery (5-7d)", 253, 20, 7.9, "#0284c7"),
        ("Ready-to-Cook (15-45d)", 184, 19, 10.5, "#f4a261"),
    ]
    origs = [
        ("Distributor & Retailer Returns", 47, 42.3, "#dc2626"),
        ("Plant Overproduction", 22, 19.8, "#f4a261"),
        ("DC Ageing & Expiry", 18, 16.2, "#00a896"),
        ("Transit & Cold-Chain", 13, 11.7, "#0b1f3a"),
    ]
    svg = ['<svg viewBox="0 0 600 225" width="100%" height="215" xmlns="http://www.w3.org/2000/svg">']
    svg.append('<text x="5" y="14" font-size="11.5" font-weight="700" fill="#0b1f3a">Wastage by Category (₹ Cr &amp; % Rev)</text>')
    y = 32
    for name, rev, w, pct, col in cats:
        bw = w * 6.5
        svg.append(f'<text x="5" y="{y+12}" font-size="10.5" font-weight="600" fill="#334e68">{name}</text>')
        svg.append(f'<rect x="5" y="{y+18}" width="{bw:.1f}" height="15" rx="3" fill="{col}"/>')
        svg.append(f'<text x="{bw+10:.1f}" y="{y+29}" font-size="10.5" font-weight="700" fill="#0b1f3a">₹{w} cr ({pct}%)</text>')
        y += 45

    svg.append('<line x1="305" y1="5" x2="305" y2="215" stroke="#cbd5e1" stroke-width="1"/>')
    svg.append('<text x="318" y="14" font-size="11.5" font-weight="700" fill="#0b1f3a">Origin of ₹90 Cr Wastage</text>')
    y = 32
    for name, sh, wcr, col in origs:
        bw = sh * 3.8
        svg.append(f'<text x="318" y="{y+12}" font-size="10.5" font-weight="600" fill="#334e68">{name}</text>')
        svg.append(f'<rect x="318" y="{y+18}" width="{bw:.1f}" height="15" rx="3" fill="{col}"/>')
        svg.append(f'<text x="{318+bw+7:.1f}" y="{y+29}" font-size="10.5" font-weight="700" fill="#0b1f3a">{sh}% (₹{wcr:.1f}cr)</text>')
        y += 45
    svg.append('<rect x="318" y="206" width="275" height="17" rx="3" fill="#fef3c7"/>')
    svg.append('<text x="324" y="218" font-size="9.5" font-weight="700" fill="#92400e">87% (₹78.3 cr) = Track 1 + 13% (₹11.7 cr) = Track 2</text>')
    svg.append('</svg>')
    return "".join(svg)

# SVG 2: Slide 7 Payback Curve + Wastage Before/After
def svg_financial_charts():
    qs = M["quarters"]
    svg = ['<svg viewBox="0 0 1200 220" width="100%" height="215" xmlns="http://www.w3.org/2000/svg">']
    # Left panel: Wastage Waterfall Before -> After
    svg.append('<text x="10" y="16" font-size="12" font-weight="700" fill="#0b1f3a">Annual Wastage Bridge: ₹90.0 Cr → ₹55.9 Cr (−37.9%)</text>')
    bars = [
        ("Baseline", 0, 90.0, "#64748b", "₹90.0"),
        ("Returns −35%", 75.2, 14.8, "#00a896", "−14.8"),
        ("Plant −40%", 67.3, 7.9, "#00a896", "−7.9"),
        ("DC Ageing −45%", 60.0, 7.3, "#00a896", "−7.3"),
        ("Transit −35%", 55.9, 4.1, "#00a896", "−4.1"),
        ("New Waste", 0, 55.9, "#0b1f3a", "₹55.9"),
    ]
    bx = 16
    scale = 1.65
    base_y = 185
    for lbl, bot, h, col, txt in bars:
        top_y = base_y - (bot + h) * scale
        bh = h * scale
        svg.append(f'<rect x="{bx}" y="{top_y:.1f}" width="66" height="{bh:.1f}" rx="3" fill="{col}"/>')
        svg.append(f'<text x="{bx+33}" y="{top_y-5:.1f}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#0b1f3a">{txt}</text>')
        svg.append(f'<text x="{bx+33}" y="202" text-anchor="middle" font-size="9.5" font-weight="600" fill="#334e68">{lbl}</text>')
        bx += 86

    # Right panel: Cumulative Cashflow Payback Curve (Q1..Q10)
    svg.append('<line x1="560" y1="8" x2="560" y2="210" stroke="#cbd5e1" stroke-width="1"/>')
    svg.append('<text x="580" y="16" font-size="12" font-weight="700" fill="#0b1f3a">Cumulative Net P&amp;L Cashflow Curve (₹ Cr, Base vs Stress Test)</text>')
    # Plot area: x from 615 to 1175 (10 pts), y zero line at y=148, y range -5 to +45 (scale 2.5 px/cr)
    zx = 615
    zy = 152
    ys = 2.45
    svg.append(f'<line x1="600" y1="{zy}" x2="1175" y2="{zy}" stroke="#94a3b8" stroke-width="1.2" stroke-dasharray="4,3"/>')
    svg.append(f'<text x="595" y="{zy+3}" text-anchor="end" font-size="9" fill="#64748b">₹0</text>')
    for val in [10, 20, 30, 40]:
        yy = zy - val * ys
        svg.append(f'<line x1="600" y1="{yy:.1f}" x2="1175" y2="{yy:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        svg.append(f'<text x="595" y="{yy+3:.1f}" text-anchor="end" font-size="9" fill="#64748b">₹{val}</text>')

    pts_base = []
    pts_stress = []
    for i, q in enumerate(qs):
        px = zx + i * 60
        yb = zy - q["cum_net_base_cr"] * ys
        yst = zy - q["cum_net_stress_cr"] * ys
        pts_base.append(f"{px},{yb:.1f}")
        pts_stress.append(f"{px},{yst:.1f}")
        svg.append(f'<text x="{px}" y="205" text-anchor="middle" font-size="9.5" font-weight="600" fill="#334e68">M{q["month_end"]}</text>')

    svg.append(f'<polyline fill="none" stroke="#f4a261" stroke-width="2.5" stroke-dasharray="5,3" points="{" ".join(pts_stress)}"/>')
    svg.append(f'<polyline fill="none" stroke="#00a896" stroke-width="3.5" points="{" ".join(pts_base)}"/>')

    for i, q in enumerate(qs):
        px = zx + i * 60
        yb = zy - q["cum_net_base_cr"] * ys
        yst = zy - q["cum_net_stress_cr"] * ys
        svg.append(f'<circle cx="{px}" cy="{yb:.1f}" r="4" fill="#0b1f3a"/>')
        if i in [3, 7, 9]:
            svg.append(f'<text x="{px}" y="{yb-8:.1f}" text-anchor="middle" font-size="9.5" font-weight="800" fill="#0b1f3a">₹{q["cum_net_base_cr"]:.1f}</text>')
        if i == 9:
            svg.append(f'<text x="{px-6}" y="{yst+13:.1f}" text-anchor="end" font-size="9.5" font-weight="700" fill="#c2410c">Stress: ₹{q["cum_net_stress_cr"]:.1f}cr</text>')

    # Callout markers
    svg.append('<rect x="735" y="34" width="165" height="36" rx="5" fill="#e6f7f5" stroke="#00a896"/>')
    svg.append('<text x="743" y="49" font-size="10" font-weight="800" fill="#0b1f3a">Break-Even: M9.5</text>')
    svg.append('<text x="743" y="62" font-size="9.5" font-weight="600" fill="#007f73">Full ₹14.5cr Payback: M13.2</text>')
    svg.append('<rect x="915" y="34" width="175" height="36" rx="5" fill="#fff7ed" stroke="#f4a261"/>')
    svg.append('<text x="923" y="49" font-size="10" font-weight="800" fill="#9a3412">Stress (25% Cut): M14.1</text>')
    svg.append('<text x="923" y="62" font-size="9.5" font-weight="600" fill="#9a3412">Still &lt;30m CFO Guardrail</text>')
    svg.append('</svg>')
    return "".join(svg)

# SVG 3: Slide 8 Carbon Intensity Waterfall
def svg_carbon_waterfall():
    svg = ['<svg viewBox="0 0 740 245" width="100%" height="235" xmlns="http://www.w3.org/2000/svg">']
    svg.append('<text x="10" y="16" font-size="12" font-weight="700" fill="#0b1f3a">Plant + Outbound Emissions Waterfall (k tCO2e/yr) &amp; Intensity (tCO2e/t)</text>')
    # Bars in k tCO2e (scale: 1.45 px per k tCO2e, base y=195)
    steps = [
        ("FY26 Base", 0, 110.0, "#475569", "110.0k", "1.019 t/t"),
        ("Empty Ret.\n34%→16%", 105.35, 4.65, "#00a896", "−4.65k", "−7.5% out"),
        ("Bimodal\nConsolid.", 99.77, 5.58, "#00a896", "−5.58k", "−9.0% out"),
        ("40 EVs +\nPartner CNG", 96.98, 2.79, "#00a896", "−2.79k", "−4.5% out"),
        ("Plant Rework\n& CIP Cut", 95.30, 1.68, "#0284c7", "−1.68k", "−3.5% plt"),
        ("Chiller AI +\nSolar PPA", 90.50, 4.80, "#0284c7", "−4.80k", "−10.0% plt"),
        ("FY29 Net", 0, 90.50, "#0b1f3a", "90.5k", "0.854 t/t"),
    ]
    bx = 22
    sc = 1.42
    by = 195
    for lbl, bot, h, col, top_t, sub_t in steps:
        ty = by - (bot + h) * sc
        bh = max(h * sc, 5)
        svg.append(f'<rect x="{bx}" y="{ty:.1f}" width="72" height="{bh:.1f}" rx="3" fill="{col}"/>')
        svg.append(f'<text x="{bx+36}" y="{ty-15:.1f}" text-anchor="middle" font-size="10.5" font-weight="800" fill="#0b1f3a">{top_t}</text>')
        svg.append(f'<text x="{bx+36}" y="{ty-4:.1f}" text-anchor="middle" font-size="9" font-weight="700" fill="#007f73">{sub_t}</text>')
        lines = lbl.split("\n")
        svg.append(f'<text x="{bx+36}" y="212" text-anchor="middle" font-size="9.5" font-weight="600" fill="#334e68">{lines[0]}</text>')
        if len(lines) > 1:
            svg.append(f'<text x="{bx+36}" y="224" text-anchor="middle" font-size="9.5" font-weight="600" fill="#334e68">{lines[1]}</text>')
        bx += 98
    # Target line at 91.8k tCO2e equivalent for 15% intensity on 106k tonnes
    ty_15 = by - 91.8 * sc
    svg.append(f'<line x1="15" y1="{ty_15:.1f}" x2="725" y2="{ty_15:.1f}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="5,3"/>')
    svg.append(f'<rect x="132" y="{ty_15+6:.1f}" width="268" height="17" rx="3" fill="#fef2f2" stroke="#fca5a5"/>')
    svg.append(f'<text x="266" y="{ty_15+18:.1f}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#dc2626">15% Guardrail Cap (≤91.8k tCO2e on 106k t)</text>')
    svg.append('</svg>')
    return "".join(svg)

slides_html = []

# SLIDE 1: COVER
slides_html.append(f"""
<div class="slide cover">
  <div>
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <span class="pill">CHAIN REACTION 2026 | ROUND 2 | BLUE YONDER PANEL</span>
      <span style="font-size:12px; color:#94a3b8; font-weight:600;">Harvest Hearth Foods | Confidential Advisory Brief</span>
    </div>
    <div class="cover-h1">Fresh-Chain Co-Pilot:<br/><span>Cutting ₹34.1 Cr Wastage &amp; 16.2% Carbon Intensity</span> Without Losing the Shelf</div>
    <div class="cover-sub">A shelf-life-coupled Demand, Inventory &amp; Bimodal Logistics AI engine—paired with human-in-the-loop governance and incentive redesign—for Harvest Hearth Foods (NCR-first scale-up).</div>
  </div>
  <div>
    <div style="display:flex; gap:12px; margin-bottom:10px;">
      <span style="background:rgba(0,168,150,0.2); border:1px solid #00a896; padding:5px 12px; border-radius:6px; font-size:12px; font-weight:700; color:#5ce1e6;">PRIMARY TRACK: #1 Intelligent Demand &amp; Inventory Management</span>
      <span style="background:rgba(244,162,97,0.2); border:1px solid #f4a261; padding:5px 12px; border-radius:6px; font-size:12px; font-weight:700; color:#fbd38d;">SUPPORTING TRACK: #2 Low-Carbon Logistics &amp; Transportation</span>
    </div>
    <div class="cover-kpis">
      <div class="ckpi"><div class="ckpi-v">₹14.5 Cr</div><div class="ckpi-l">24-Month Total Spend</div><div class="ckpi-s">₹3.5 Cr buffer below ₹18 Cr cap</div></div>
      <div class="ckpi amb"><div class="ckpi-v">13.2 Mos</div><div class="ckpi-l">Full Capital Payback</div><div class="ckpi-s">Break-even M9.5 (≤30m guardrail)</div></div>
      <div class="ckpi"><div class="ckpi-v">−16.2%</div><div class="ckpi-l">tCO2e / Tonne Dispatched</div><div class="ckpi-s">1.019 → 0.854 t/t (beats 15% loan trigger)</div></div>
      <div class="ckpi amb"><div class="ckpi-v">≥97.2%</div><div class="ckpi-l">MT &amp; Q-Comm Fill Rate</div><div class="ckpi-s">Protected via hard SLA constraint</div></div>
    </div>
    <div style="margin-top:22px; display:flex; justify-content:space-between; font-size:11px; color:#94a3b8; border-top:1px solid rgba(255,255,255,0.15); padding-top:10px;">
      <span>Scope: 3 Plants (Ghaziabad, Jaipur, Ludhiana) | 9 DCs | 2,400 Distributors | 140k Retail Outlets</span>
      <span>Scenario A: Balanced Joint Engine + Plant Green-Ops | Dec 2026</span>
    </div>
  </div>
</div>
""")

# SLIDE 2: PRIORITISATION & EXCLUSIONS (Objective 1)
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">01 | Strategic Prioritisation &amp; Scope Discipline</span><span class="hdr-title">Attacking 87% of Wastage &amp; 56% of Emissions—With Explicit Trade-Offs</span></div>
    <span class="hdr-tag">Objective 1 • 20% Rubric</span>
  </div>
  <div class="action-bar"><span>Advisor Thesis:</span> Coupling Track 1 (Demand &amp; Inventory) with Track 2 (Low-Carbon Logistics) directly rescues both failed pilots, closes the ₹22.15 Cr credit-note blind spot, and avoids diffusing ₹18 Cr across low-ROI initiatives.</div>
  <div class="body">
    <div class="row f1">
      <div class="col f13">
        <div class="card-teal">
          <div class="ctitle">Why This Primary + Supporting Pair Wins <span class="badge b-teal">Chosen Focus</span></div>
          <ul class="tight">
            <li><strong>Primary — #1 Intelligent Demand &amp; Inventory Management:</strong> Targets <strong>87% of ₹90 cr wastage (₹78.3 cr)</strong> across Returns (47%), Plant Overproduction (22%), and DC Ageing (18%).</li>
            <li><strong>Supporting — #2 Low-Carbon Logistics &amp; Transportation:</strong> Targets <strong>56.4% of 110k tCO2e/yr (62k t outbound)</strong>, <strong>34% empty return trips</strong>, and <strong>13% transit/cold-chain loss (₹11.7 cr)</strong>.</li>
            <li><strong>Why Together:</strong> Cutting production alone shrinks dispatched tonnes too—leaving <code>tCO2e/t</code> flat. Outbound bimodal consolidation + backhauls + plant chiller/solar PPA guarantees <strong>−16.2% intensity</strong>.</li>
          </ul>
        </div>
        <div class="card-amber">
          <div class="ctitle">Reconciling Finance (7.8%) vs Ops (5.9%) Wastage <span class="badge b-amber">Data Trap Solved</span></div>
          <div style="display:flex; gap:12px; align-items:center;">
            <div style="flex:1; font-size:11.2px; line-height:1.35;">
              <strong>Finance 7.8% (₹90.0 cr)</strong> is true P&amp;L loss (physical scrap + credit notes). <strong>Ops 5.9% (₹67.85 cr)</strong> misses <strong>~1.9% (₹22.15 cr)</strong> of market returns settled weeks later via credit notes.<br/>
              <strong>Decision:</strong> Anchor CFO payback on <strong>7.8% (₹90 cr)</strong>; track Ops 5.9% for physical flow; unify via real-time digital credit-note capture.
            </div>
            <div style="width:170px; background:#fff; border:1px solid #f4a261; border-radius:6px; padding:8px; text-align:center;">
              <div style="font-size:19px; font-weight:800; color:#c2410c;">₹22.15 Cr</div>
              <div style="font-size:10px; font-weight:700; color:#486581;">Hidden Credit-Note Lag</div>
              <div style="font-size:9.5px; color:#64748b;">Unseen by Jaipur AI pilot</div>
            </div>
          </div>
        </div>
      </div>
      <div class="col f12">
        <div class="card f1" style="border-top:4px solid #dc2626;">
          <div class="ctitle">What We Deliberately Will NOT Do (&amp; Why) <span class="badge b-red">Excluded</span></div>
          <table>
            <thead><tr><th>Deliberate Exclusion</th><th>Track</th><th>Advisor Rationale (₹18 Cr / 24m)</th></tr></thead>
            <tbody>
              <tr><td><strong>Upstream 28k-Farmer / 410-VCC Sourcing AI</strong></td><td>Track 4</td><td>Raw-milk supply isn't the expiry bottleneck; rural digitization would consume &gt;₹10 cr with slow P&amp;L payback.</td></tr>
              <tr><td><strong>Multilayer Plastic Packaging / EPR Redesign</strong></td><td>Track 3</td><td>Material R&amp;D &amp; shelf-life validation take &gt;24–36 months; zero impact before Jan Board or 30m payback.</td></tr>
              <tr><td><strong>Full Distributor DMS / ERP Rip-and-Replace</strong></td><td>IT Heavy</td><td>Forcing software on 40% paper distributors triggers switching; use zero-friction WhatsApp OCR instead.</td></tr>
              <tr><td><strong>3PL Fleet Insourcing or Mass EV Buying</strong></td><td>Capex</td><td>Buying reefers busts ₹18 cr immediately; 40 NCR EVs are summer-untested—use pre-dawn loops + 3PL sharing.</td></tr>
              <tr><td><strong>Standalone ESG Dashboard / Carbon Offsets</strong></td><td>Track 6</td><td>Offsets violate operational <code>tCO2e/t</code> loan rules; reporting sits inside the live operational co-pilot.</td></tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
  {footer(2)}
</div>
""")

# SLIDE 3: DIAGNOSIS & PILOT AUTOPSY
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">02 | Problem Diagnosis &amp; Data Gaps</span><span class="hdr-title">Why ₹90 Cr Bleeds &amp; Why Two Earlier AI Pilots Failed</span></div>
    <span class="hdr-tag">Problem Structuring • 20% Rubric</span>
  </div>
  <div class="action-bar"><span>Core Insight:</span> Past pilots failed not from weak math, but from misaligned incentives (60% overrides, per-trip pay), missing credit-note/RSL data, and treating all shelf lives alike.</div>
  <div class="body">
    <div class="card" style="padding:10px 14px;">
      {svg_waste_charts()}
    </div>
    <div class="row f1">
      <div class="card f1">
        <div class="ctitle">Autopsy of Two Failed AI Pilots <span class="badge b-amber">Root Causes</span></div>
        <table>
          <thead><tr><th>Failed Pilot</th><th>Observed Failure</th><th>True Structural Cause</th><th>Our Fix</th></tr></thead>
          <tbody>
            <tr><td><strong>Jaipur Demand</strong><br/>(6 mos)</td><td>Error 38%→29%, but <strong>60% overrides</strong>; waste flat</td><td>Black-box point forecast; asymmetric blame for stock-outs; Ops blind to ₹22.15 cr credit-note lag</td><td>Glass-box drivers, ±15% band, FVA tracking &amp; Net Realized KPI</td></tr>
            <tr><td><strong>Ghaziabad Route</strong><br/>(4 mos)</td><td><strong>−6% km</strong>, but fleet resisted; 2 distributors threatened exit</td><td>Paid per trip (not km); shorter km didn't pay more; rigid routing ignored GT relationships</td><td>Trip-floor + load/backhaul profit-share + AI-Acceptor rule</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card f1">
        <div class="ctitle">Closing the 5 Case Data Gaps Leanly <span class="badge b-navy">No ERP Needed</span></div>
        <table>
          <thead><tr><th>Data Gap in Brief</th><th>Lean Capture &amp; Modeling Fix</th></tr></thead>
          <tbody>
            <tr><td><strong>18% retail POS; 40% paper dist.</strong></td><td>Hierarchical Bayesian pooling from 18% digital + WhatsApp photo OCR</td></tr>
            <tr><td><strong>No DC batch ageing / expiry</strong></td><td>Assume plant mfg date exists; QR/mobile Gate-In/Out scan at 9 DCs</td></tr>
            <tr><td><strong>Weather, festival, promos</strong></td><td>IMD temp/heatwave API + regional fasting/festival + MT/QC promo feed</td></tr>
            <tr><td><strong>Loggers on 220/1,100 trucks</strong></td><td>450 reusable BLE tags on high-risk lanes + ML Thermal-Decay Twin</td></tr>
            <tr><td><strong>Emission &amp; vendor benchmarks</strong></td><td>GLEC/ISO-14083 + CEA India grid factors + local SaaS/BLE quotes (App.)</td></tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
  {footer(3)}
</div>
""")

# SLIDE 4: CORE AI ARCHITECTURE & COCKPIT
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">03 | AI Solution Architecture</span><span class="hdr-title">Shelf-Life-Coupled Joint Engine: Demand × Batch RSL × Carbon</span></div>
    <span class="hdr-tag">AI &amp; Innovation • 30% Rubric</span>
  </div>
  <div class="action-bar"><span>Why AI Beats Simple Rules:</span> Sparse 40%-paper demand, nonlinear heatwave×festival spikes, and joint batch-age-to-channel-to-fleet allocation exceed static min-max or FIFO rules.</div>
  <div class="body">
    <div class="card" style="padding:10px 14px;">
      <div class="ctitle">End-to-End Decision Architecture (What AI Decides vs Where Humans Stay in Control) <span class="badge b-teal">Counterfactual Co-Optimization</span></div>
      <svg viewBox="0 0 1180 148" width="100%" height="142" xmlns="http://www.w3.org/2000/svg">
        <rect x="4" y="10" width="215" height="126" rx="7" fill="#f1f5f9" stroke="#94a3b8"/>
        <text x="14" y="29" font-size="11" font-weight="800" fill="#0b1f3a">1. SPARSE DATA FUSION</text>
        <text x="14" y="47" font-size="9.8" fill="#334e68">• 18% Retail POS + 60% Digital Dist.</text>
        <text x="14" y="63" font-size="9.8" fill="#334e68">• WhatsApp OCR (40% paper slips)</text>
        <text x="14" y="79" font-size="9.8" fill="#334e68">• IMD Heatwave + Festival + Promos</text>
        <text x="14" y="95" font-size="9.8" fill="#334e68">• QR DC Gate-In (Batch RSL)</text>
        <text x="14" y="111" font-size="9.8" fill="#334e68">• 220 Loggers + 450 BLE + e-POD</text>
        <text x="14" y="127" font-size="9.5" font-weight="700" fill="#007f73">→ Unified Net Sell-Through Ledger</text>

        <polygon points="225,65 241,73 225,81" fill="#00a896"/>
        <rect x="246" y="10" width="235" height="126" rx="7" fill="#e6f7f5" stroke="#00a896" stroke-width="1.5"/>
        <text x="256" y="29" font-size="11" font-weight="800" fill="#0b1f3a">2. PROBABILISTIC DEMAND</text>
        <text x="256" y="47" font-size="9.8" fill="#102a43">• Hierarchical Bayesian Transfer</text>
        <text x="256" y="63" font-size="9.8" fill="#102a43">  Pools priors from 18% digital to</text>
        <text x="256" y="77" font-size="9.8" fill="#102a43">  40% paper clusters by pin-code</text>
        <text x="256" y="94" font-size="9.8" fill="#102a43">• Quantile Output (P10 / P50 / P90)</text>
        <text x="256" y="110" font-size="9.8" fill="#102a43">• Predicts Net Demand + Return Risk</text>
        <text x="256" y="127" font-size="9.5" font-weight="700" fill="#007f73">→ Error 38% → ~21% (with credit data)</text>

        <polygon points="487,65 503,73 487,81" fill="#00a896"/>
        <rect x="508" y="10" width="275" height="126" rx="7" fill="#0b1f3a"/>
        <text x="518" y="29" font-size="11" font-weight="800" fill="#5ce1e6">3. JOINT RSL-MARGIN-CARBON ENGINE</text>
        <text x="518" y="48" font-size="9.8" fill="#ffffff">AI jointly decides Qty × Batch RSL × Fleet:</text>
        <text x="518" y="65" font-size="9.8" fill="#e2e8f0">Max [Net Margin − Credit-Note Risk − CO2]</text>
        <text x="518" y="81" font-size="9.8" fill="#fbd38d">Subject to: P(Fill Rate) ≥ 97% (MT &amp; QC)</text>
        <text x="518" y="98" font-size="9.8" fill="#e2e8f0">• Short-RSL → Daily Q-Comm / HoReCa</text>
        <text x="518" y="114" font-size="9.8" fill="#e2e8f0">• Fresh-RSL → Slow GT Kiranas / MT</text>
        <text x="518" y="129" font-size="9.5" font-weight="700" fill="#5ce1e6">→ Bimodal EV vs Heavy Backhaul Dispatch</text>

        <polygon points="789,65 805,73 789,81" fill="#f4a261"/>
        <rect x="810" y="10" width="365" height="126" rx="7" fill="#fff7ed" stroke="#f4a261" stroke-width="1.5"/>
        <text x="820" y="29" font-size="11" font-weight="800" fill="#9a3412">4. HUMAN-IN-THE-LOOP GUARDRAILS</text>
        <text x="820" y="48" font-size="9.8" fill="#102a43"><tspan font-weight="700">• Planners:</tspan> ±15% auto-band; outside ±15% needs</text>
        <text x="820" y="62" font-size="9.8" fill="#102a43">  1-click reason tag; weekly FVA scorecard</text>
        <text x="820" y="79" font-size="9.8" fill="#102a43"><tspan font-weight="700">• Distributors:</tspan> AI = Acceptor only (never auto-</text>
        <text x="820" y="93" font-size="9.8" fill="#102a43">  rejects); ASM validates spikes; 3-strike abuse rule</text>
        <text x="820" y="110" font-size="9.8" fill="#102a43"><tspan font-weight="700">• Dispatchers:</tspan> Approve load/EV exceptions in</text>
        <text x="820" y="124" font-size="9.8" fill="#102a43">  summer heatwaves (&gt;42°C) via Thermal Twin</text>
      </svg>
    </div>
    <div class="row f1">
      <div class="card f12">
        <div class="ctitle">Glass-Box Planner Co-Pilot (Prototype Preview) <span class="badge b-navy" style="white-space:nowrap;">Anti-Black-Box UX</span></div>
        <div style="background:#0f172a; color:#f8fafc; border-radius:6px; padding:10px 12px; font-size:10.8px;">
          <div style="display:flex; justify-content:space-between; border-bottom:1px solid #334155; padding-bottom:6px; margin-bottom:7px;">
            <span><strong>SKU:</strong> Fresh Paneer 200g | <strong>DC:</strong> NCR-South | <strong>RSL Mix:</strong> 14d &amp; 22d</span>
            <span style="color:#5ce1e6; font-weight:700;">REC: 1,420 kg (Band: 1,210–1,630)</span>
          </div>
          <div style="display:flex; gap:10px; margin-bottom:7px;">
            <div style="flex:1; background:#1e293b; padding:6px 8px; border-radius:4px;">
              <div style="color:#94a3b8; font-size:9.5px;">DRIVER DECOMPOSITION</div>
              <div>Base Trend: <strong>1,280 kg</strong> | Navratri/Promo: <strong style="color:#4ade80;">+260 kg</strong> | Return-Risk Haircut: <strong style="color:#fbbf24;">−120 kg</strong></div>
            </div>
            <div style="width:175px; background:#1e293b; padding:6px 8px; border-radius:4px;">
              <div style="color:#94a3b8; font-size:9.5px;">RUPEE RISK TRADE-OFF</div>
              <div>Stockout Risk: <strong style="color:#f87171;">₹18.4k</strong> vs Expiry: <strong style="color:#4ade80;">₹4.2k</strong></div>
            </div>
          </div>
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:10px; color:#cbd5e1;">
            <span><strong>Channel Split:</strong> 600 kg (14d RSL) → Q-Comm | 820 kg (22d RSL) → GT/MT</span>
            <span style="background:#00a896; color:#fff; padding:2px 8px; border-radius:4px; font-weight:700;">[Accept] [Override ±15% + Tag]</span>
          </div>
        </div>
      </div>
      <div class="card f1">
        <div class="ctitle">Why Simple Rules Fail vs AI <span class="badge b-teal">Justified Complexity</span></div>
        <ul class="tight">
          <li><strong>Rule Limits:</strong> Static moving averages fail when 40% distributors report on paper and 1.9% returns lag by weeks.</li>
          <li><strong>RSL Arbitrage:</strong> Human planners cannot manually match 100s of batch expiry dates across 4 channels × 9 DCs daily.</li>
          <li><strong>Thermal Coupling:</strong> Weather forecasts shift <em>both</em> buttermilk demand spikes (+25%) and cold-chain spoilage risk simultaneously.</li>
        </ul>
      </div>
    </div>
  </div>
  {footer(4)}
</div>
""")

# SLIDE 5: BIMODAL LOGISTICS & COLD CHAIN
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">04 | Supporting Track Innovation: Low-Carbon Logistics</span><span class="hdr-title">Bimodal Shelf-Life Fleet, Pre-Dawn EVs &amp; 34%→16% Backhaul Matching</span></div>
    <span class="hdr-tag">AI &amp; Logistics • 30% Rubric</span>
  </div>
  <div class="action-bar"><span>Key Differentiator:</span> Instead of one-size-fits-all routing (which failed in Ghaziabad), fleet cadence &amp; vehicle size match product shelf life—slashing trips/tonne and shielding EVs from summer heat.</div>
  <div class="body">
    <div class="row f1">
      <div class="card-teal f1">
        <div class="ctitle">Tier 1 Fleet: Ultra-Fresh Fast-Flow (5–10 Days) <span class="badge b-teal">Curd • Buttermilk • Bakery</span></div>
        <ul class="tight">
          <li><strong>Cadence:</strong> Daily / high-frequency small-lot milk-runs (matches Q-comm 3x growth &amp; stops kiranas hoarding stock).</li>
          <li><strong>Vehicle Match:</strong> Lean LCVs + <strong>40 NCR Electric Vans</strong> on dense urban loops (&lt;60 km/loop).</li>
          <li><strong>Summer Heat Fix:</strong> Lock EVs to <strong>Pre-Dawn / Early-AM Windows (4:00–10:00 AM)</strong>—avoids &gt;42°C afternoon battery &amp; chiller drain!</li>
          <li><strong>Impact:</strong> Cuts GT returns on 5–10d SKUs while maximizing EV uptime with zero new EV capex.</li>
        </ul>
      </div>
      <div class="card f1" style="border:1.5px solid #0b1f3a;">
        <div class="ctitle">Tier 2 Fleet: Consolidated Heavy &amp; Backhaul (15–45 Days) <span class="badge b-navy">Paneer • Cheese • RTC</span></div>
        <ul class="tight">
          <li><strong>Cadence:</strong> Shift from wasteful daily LTL to <strong>2–3x/week high-fill consolidated drops</strong> (AI checks DC RSL buffer).</li>
          <li><strong>Vehicle Match:</strong> Larger insulated/reefer trucks with higher payload density (+22% load factor → lower <code>tCO2e/tonne</code>).</li>
          <li><strong>Empty Return Attack (34% → 16%):</strong> AI pairs return legs with reusable crate/tray recovery, inter-DC balancing, &amp; compatible partner backhauls.</li>
          <li><strong>Smart Co-Load Guardrail:</strong> In thin rural/outer GT zones, AI dynamically co-loads Tier 1+2 so split fleets never add miles.</li>
        </ul>
      </div>
    </div>
    <div class="row">
      <div class="card f13">
        <div class="ctitle">Closing the 880-Truck Logger &amp; DC Ageing Gap for &lt;₹2.6 Cr <span class="badge b-amber">Low-Cost Telemetry</span></div>
        <table>
          <thead><tr><th>Layer</th><th>Current Blind Spot</th><th>Low-Cost Practical Solution</th><th>Cost &amp; Impact</th></tr></thead>
          <tbody>
            <tr><td><strong>DC Batch RSL</strong></td><td>Zero batch ageing data at 9 DCs (18% waste)</td><td>Smartphone QR/GS1 pallet scans at DC Gate-In/Out feeding live FEFO</td><td>~₹0.4 cr; unlocks RSL-to-Channel matching</td></tr>
            <tr><td><strong>Stratified BLE</strong></td><td>Loggers on only 220 / 1,100 trucks (20%)</td><td>450 reusable NFC/BLE temp-tags rotated onto high-risk summer/long routes</td><td>~₹1.2 cr; driver phone auto-reads at e-POD</td></tr>
            <tr><td><strong>Thermal Twin</strong></td><td>880 trucks unlogged daily (13% transit loss)</td><td>ML physics twin infers spoilage risk from 220 loggers + IMD route temp + stops</td><td>~₹1.0 cr; triggers proactive T-1 diversion</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card-navy f1" style="display:flex; flex-direction:column; justify-content:space-between;">
        <div class="ctitle">Bimodal Logistics Impact</div>
        <div style="display:grid; grid-template-columns:1fr 1fr; gap:8px; margin-top:4px;">
          <div style="background:rgba(255,255,255,0.08); padding:8px; border-radius:6px;">
            <div style="font-size:20px; font-weight:800; color:#5ce1e6;">34% → 16%</div>
            <div style="font-size:10px; color:#cbd5e1;">Empty Return Trips</div>
          </div>
          <div style="background:rgba(255,255,255,0.08); padding:8px; border-radius:6px;">
            <div style="font-size:20px; font-weight:800; color:#fbd38d;">−21.0%</div>
            <div style="font-size:10px; color:#cbd5e1;">Outbound tCO2e/yr</div>
          </div>
          <div style="background:rgba(255,255,255,0.08); padding:8px; border-radius:6px;">
            <div style="font-size:20px; font-weight:800; color:#5ce1e6;">4–10 AM</div>
            <div style="font-size:10px; color:#cbd5e1;">EV Heat-Safe Window</div>
          </div>
          <div style="background:rgba(255,255,255,0.08); padding:8px; border-radius:6px;">
            <div style="font-size:20px; font-weight:800; color:#fbd38d;">₹3.5 Cr/yr</div>
            <div style="font-size:10px; color:#cbd5e1;">Net Freight Savings</div>
          </div>
        </div>
      </div>
    </div>
  </div>
  {footer(5)}
</div>
""")

# SLIDE 6: MAKE IT STICK (Objective 3)
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">05 | Make It Stick: Adoption, Policy &amp; Incentive Redesign</span><span class="hdr-title">Winning Over Planners, 2,400 Distributors &amp; 70% 3PL Fleets</span></div>
    <span class="hdr-tag">Objective 3 • Human Oversight</span>
  </div>
  <div class="action-bar"><span>Adoption Rule:</span> Algorithms fail when they take away autonomy or income. Our design keeps humans in control of exceptions and makes every partner earn <em>more</em> by cutting waste and empty miles.</div>
  <div class="body">
    <div class="row f1">
      <div class="card f1" style="border-top:5px solid #0b1f3a; display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="ctitle">1. Planners &amp; Sales (ASMs) <span class="badge b-navy">Fix 60% Overrides</span></div>
          <ul class="tight">
            <li><strong>Glass-Box Trust:</strong> Shows Base + Weather/Festival + Return-Risk drivers &amp; ₹ Stockout vs Expiry trade-off—never a bare number.</li>
            <li><strong>±15% Auto-Band:</strong> Orders inside ±15% flow smoothly; overrides beyond ±15% require a 1-click reason tag (wedding, local promo, strike).</li>
            <li><strong>FVA Governance:</strong> Weekly <em>Forecast Value Added</em> shows whether human overrides improved or hurt accuracy.</li>
            <li><strong>KPI Shift:</strong> Move ASMs from <em>Gross Primary Billing</em> to <strong>Net Realized Sales (Dispatch − Credit Notes) + ≥97% SLA</strong>.</li>
          </ul>
        </div>
        <div style="background:#f1f5f9; padding:7px 10px; border-radius:5px; font-size:10.5px; font-weight:700; color:#0b1f3a; margin-top:8px;">Result: Overrides drop from 60% → &lt;15% while preserving local street intelligence.</div>
      </div>

      <div class="card f1" style="border-top:5px solid #00a896; display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="ctitle">2. Distributors &amp; Kiranas <span class="badge b-teal">Fix 47% Returns</span></div>
          <ul class="tight">
            <li><strong>AI = Acceptor Only:</strong> AI <em>never</em> auto-rejects an order or credit note (prevents competitor switching in 52% GT).</li>
            <li><strong>Human Exception Loop:</strong> Excess orders above AI band are auto-routed to the ASM for 1-tap approval on genuine local spikes.</li>
            <li><strong>Freshness Bonus:</strong> <strong>+0.75% to +1.5% quarterly rebate</strong> for distributors keeping returns &lt;3% (self-funded from saved waste).</li>
            <li><strong>3-Strike Governance:</strong> Only <em>chronic repeat rejectors</em> whose excess orders expire face stepped return-cover reduction (100% → 75% → 50%).</li>
          </ul>
        </div>
        <div style="background:#e6f7f5; padding:7px 10px; border-radius:5px; font-size:10.5px; font-weight:700; color:#007f73; margin-top:8px;">Result: Protects 52% GT loyalty while cutting returns 35% (₹14.8 cr/yr saved).</div>
      </div>

      <div class="card f1" style="border-top:5px solid #f4a261; display:flex; flex-direction:column; justify-content:space-between;">
        <div>
          <div class="ctitle">3. 3PL Fleets &amp; Drivers <span class="badge b-amber">Fix Trip-Pay Clash</span></div>
          <ul class="tight">
            <li><strong>End Pure Per-Trip Penalty:</strong> Replace flat trip rates with <strong>Guaranteed Trip Floor + Load/Drop Efficiency Bonus</strong>.</li>
            <li><strong>35% Backhaul Profit-Share:</strong> Fleet partners earn 35% of savings/revenue on AI-matched return loads (empty rate 34% → 16%).</li>
            <li><strong>Driver Turnaround Win:</strong> Scheduled e-POD dock windows cut plant/DC detention by 30–45 mins/trip—more daily trips per driver.</li>
            <li><strong>Zero-Risk EV Terms:</strong> 40 EV drivers get fixed pre-dawn urban shift pay—no range anxiety or afternoon heat exposure.</li>
          </ul>
        </div>
        <div style="background:#fff7ed; padding:7px 10px; border-radius:5px; font-size:10.5px; font-weight:700; color:#9a3412; margin-top:8px;">Result: 3PL net revenue per truck-day rises +12–18%, turning resistance into pull.</div>
      </div>
    </div>
    <div class="card-navy" style="padding:9px 16px; display:flex; justify-content:space-between; align-items:center;">
      <span style="font-size:12px; font-weight:700; color:#5ce1e6;">ZERO-FRICTION CHANGE MANAGEMENT:</span>
      <span style="font-size:11.5px;">40% paper distributors use <strong>WhatsApp invoice/return photo OCR</strong> (no software install) • 3PL transition pool (₹3.2 cr) guarantees zero income dip in Months 1–6.</span>
    </div>
  </div>
  {footer(6)}
</div>
""")

# SLIDE 7: FINANCIAL VIABILITY & PAYBACK (Objective 4)
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">06 | Business Impact &amp; Financial Viability</span><span class="hdr-title">₹14.5 Cr Spend Delivers ₹32.0 Cr/Yr P&amp;L Benefit &amp; 13.2-Month Payback</span></div>
    <span class="hdr-tag">Objective 4 • 20% Rubric</span>
  </div>
  <div class="action-bar"><span>CFO Auditability:</span> Even after an explicit 80% COGS/credit-note realization haircut, full ₹14.5 cr investment pays back in <strong>Month 13.2</strong> (and Month 14.1 break-even under a 25% downside stress test).</div>
  <div class="body">
    <div class="kpi-grid">
      <div class="kpi navy"><div class="kpi-val">₹14.50 Cr</div><div class="kpi-lbl">24m Capex + Opex Spend</div><div class="kpi-sub">₹5.3cr Capex + ₹9.2cr Opex (₹3.5cr buffer)</div></div>
      <div class="kpi"><div class="kpi-val">₹34.11 Cr/yr</div><div class="kpi-lbl">Gross Wastage Avoided</div><div class="kpi-sub">Wastage drops 7.8% → 4.86% at scale</div></div>
      <div class="kpi amber"><div class="kpi-val">₹31.99 Cr/yr</div><div class="kpi-lbl">Conservative P&amp;L EBIT Gain</div><div class="kpi-sub">₹27.3cr (80% haircut) + ₹3.5cr freight + ₹1.2cr SLA</div></div>
      <div class="kpi"><div class="kpi-val">₹41.24 Cr</div><div class="kpi-lbl">30-Month Net Cumulative Value</div><div class="kpi-sub">Stress Test (25% waste cut): ₹20.01 Cr net</div></div>
    </div>
    <div class="card" style="padding:8px 12px;">
      {svg_financial_charts()}
    </div>
    <div class="row f1">
      <div class="card f13">
        <div class="ctitle">24-Month Investment Breakdown (≤ ₹18.0 Cr Guardrail) <span class="badge b-navy">Budget</span></div>
        <table>
          <thead><tr><th>Workstream</th><th class="num">Capex</th><th class="num">24m Opex</th><th class="num">Total (Cr)</th></tr></thead>
          <tbody>
            <tr><td>AI Engine, MLOps &amp; Glass-Box Co-Pilot</td><td class="num">₹2.40</td><td class="num">₹1.80</td><td class="num">₹4.20</td></tr>
            <tr><td>WhatsApp OCR &amp; Credit-Note Ledger</td><td class="num">₹0.60</td><td class="num">₹0.60</td><td class="num">₹1.20</td></tr>
            <tr><td>DC QR Gate-In + 450 BLE Tags + Twin</td><td class="num">₹1.50</td><td class="num">₹1.10</td><td class="num">₹2.60</td></tr>
            <tr><td>3PL Backhaul &amp; Freshness Transition Pool</td><td class="num">₹0.00</td><td class="num">₹3.20</td><td class="num">₹3.20</td></tr>
            <tr><td>Change Mgmt, Training, PMO &amp; Reserve</td><td class="num">₹0.80</td><td class="num">₹2.50</td><td class="num">₹3.30</td></tr>
            <tr><td><strong>Total 24-Month Investment</strong></td><td class="num"><strong>₹5.30</strong></td><td class="num"><strong>₹9.20</strong></td><td class="num"><strong>₹14.50 Cr</strong></td></tr>
          </tbody>
        </table>
      </div>
      <div class="card-teal f1">
        <div class="ctitle">Service Level Guardrail Impact <span class="badge b-teal">No Shelf Loss</span></div>
        <ul class="tight">
          <li><strong>Modern Trade (21% rev) &amp; Q-Comm (15%, 3x growth):</strong> Hard <code>P(Fill) ≥ 97%</code> optimizer constraint + priority short-RSL allocation maintains <strong>≥97.2% fill rate</strong>, avoiding ~₹1.2 cr/yr penalties.</li>
          <li><strong>General Trade (52% rev):</strong> Daily Tier-1 curd/bakery runs prevent kirana stock-outs while cutting hoarding returns.</li>
          <li><strong>HoReCa (12% rev):</strong> Absorbs predictable medium-RSL batches smoothly.</li>
        </ul>
      </div>
    </div>
  </div>
  {footer(7)}
</div>
""")

# SLIDE 8: EMISSIONS INTENSITY & VERIFICATION
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">07 | Emissions Intensity &amp; Sustainability-Linked Loan</span><span class="hdr-title">Beating the 15% tCO2e/Tonne Guardrail (1.019 → 0.854 tCO2e/t = −16.2%)</span></div>
    <span class="hdr-tag">Guardrail #4 • Verifiable MRV</span>
  </div>
  <div class="action-bar"><span>Critical Math Catch:</span> Cutting overproduction lowers <em>both</em> emissions and dispatched tonnes—so intensity stays flat unless logistics/plant intensity drops. Our Dual-Engine cuts <strong>19,500 tCO2e/yr</strong>!</div>
  <div class="body">
    <div class="row f1">
      <div class="card f2" style="padding:10px 14px;">
        {svg_carbon_waterfall()}
      </div>
      <div class="col f1">
        <div class="card-navy">
          <div class="ctitle">Intensity Equation (Labeled)</div>
          <div style="font-size:11px; line-height:1.45;">
            <strong>FY26 Proxy Baseline:</strong><br/>
            110,000 tCO2e / ~108,000 t dispatched* = <strong style="color:#fbd38d;">1.019 tCO2e/t</strong><br/><br/>
            <strong>FY29 Target State:</strong><br/>
            90,500 tCO2e / ~106,000 t dispatched** = <strong style="color:#5ce1e6;">0.854 tCO2e/t</strong><br/><br/>
            <span style="font-size:14px; font-weight:800; color:#4ade80;">Net Intensity Cut: −16.2%</span><br/>
            <span style="font-size:10px; color:#cbd5e1;">(Absolute emissions cut: −17.7%; +1.2% safety buffer above 15% loan trigger)</span>
          </div>
        </div>
        <div class="card-amber" style="font-size:10.5px; line-height:1.35;">
          <strong>*Tonnage Assumption (Sec. 5):</strong> Blended net realization ₹115/kg (~100k t sold + ~8k t wasted dispatch = 108k t). **FY29 reflects −3.0k t fewer wasted dispatches + ~1.0k t higher MT/QC fulfilled volume.
        </div>
      </div>
    </div>
    <div class="row">
      <div class="card f1">
        <div class="ctitle">Why Dual-Engine (Outbound + Plant) Is Essential <span class="badge b-teal">No Offsets</span></div>
        <table>
          <thead><tr><th>Scope</th><th>Baseline</th><th>Action Levers</th><th>Cut</th><th>FY29 Net</th></tr></thead>
          <tbody>
            <tr><td><strong>Outbound Logistics</strong></td><td>62,000 t</td><td>Empty backhauls 34%→16% (−4.65k) + Bimodal consolidation (−5.58k) + Pre-dawn 40 EVs &amp; partner CNG (−2.79k)</td><td><strong>−21.0%</strong></td><td>48,980 t</td></tr>
            <tr><td><strong>Plants (Scope 1&amp;2)</strong></td><td>48,000 t</td><td>Overproduction/CIP rework cut (−1.68k) + Chiller setpoint AI &amp; Open-Access Solar PPA at 3 plants (−4.80k)</td><td><strong>−13.5%</strong></td><td>41,520 t</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card f1">
        <div class="ctitle">Lender-Grade Verifiable MRV Stack <span class="badge b-navy">ISO-14083 / CEA</span></div>
        <ul class="tight">
          <li><strong>Activity Data:</strong> Actual tonnes dispatched from plant weighbridges/e-POD; km &amp; fuel from FASTag/GPS &amp; 3PL fuel-slips; metered kWh at 3 plants.</li>
          <li><strong>Public Emission Factors:</strong> GLEC Framework v3 / India GHG Program diesel factors + CEA India Grid EF + Third-party Green PPA I-REC certificates.</li>
          <li><strong>Loan Trigger:</strong> Quarterly intensity ledger audited annually—unlocking cheaper debt rate by FY29.</li>
        </ul>
      </div>
    </div>
  </div>
  {footer(8)}
</div>
""")

# SLIDE 9: TAKE A STAND, ROADMAP & RISKS (Objectives 5 & 6)
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">08 | Strategic Stand, Phased Roadmap &amp; Risk Fallbacks</span><span class="hdr-title">NCR-First Fast Start: Visible Results by Jan Board, National Scale in 24 Mos</span></div>
    <span class="hdr-tag">Objectives 5 &amp; 6 • 15% Rubric</span>
  </div>
  <div class="action-bar"><span>Our Stand:</span> Launch fast in <strong>NCR only</strong> (Ghaziabad plant + NCR DCs + 40 EVs) to deliver Jan Board proof and fix trust/incentive bugs before scaling—NOT a slow company-wide ERP/AI build.</div>
  <div class="body">
    <div class="row">
      <div class="card-teal f13">
        <div class="ctitle">Why NCR-First vs Company-Wide Platform First <span class="badge b-teal">Clear Choice</span></div>
        <ul class="tight">
          <li><strong>Why NCR Wins Now:</strong> HQ density (~48% est. rev), highest Q-comm (3x) &amp; MT concentration, all <strong>40 trial EVs already in NCR</strong>, and lets us fix Ghaziabad 3PL/distributor friction in 1 dense ring-fence before scaling.</li>
          <li><strong>Jan Board Urgency:</strong> Platform-first yields zero P&amp;L proof in 30–45 days; NCR-first puts real FVA &amp; ledger wins on the table in January.</li>
        </ul>
      </div>
      <div class="card-amber f1">
        <div class="ctitle">What Evidence Would Change Our Mind? <span class="badge b-amber">Reversal Triggers</span></div>
        <ul class="tight">
          <li><strong>Switch to Jaipur-First if:</strong> NCR GT distributor churn exceeds <strong>&gt;3% volume in 60 days</strong> OR Jaipur SKUs show higher weather-driven waste variance.</li>
          <li><strong>Switch to National Data Layer First if:</strong> Cross-region priors fail (&lt;20% generalization from NCR to Jaipur/Ludhiana) or MT/Q-comm chains demand unified national SLA integration immediately.</li>
        </ul>
      </div>
    </div>
    <div class="card" style="padding:9px 14px;">
      <div class="ctitle">4-Horizon Rollout Roadmap (Jan Board → 90 Days → 12 Months → 24 Months) <span class="badge b-navy">Phased Execution</span></div>
      <table>
        <thead><tr><th style="width:17%;">Horizon</th><th style="width:30%;">Demand, Inventory &amp; Governance</th><th style="width:30%;">Bimodal Logistics &amp; Plant Carbon</th><th style="width:23%;">Board / P&amp;L Milestone</th></tr></thead>
        <tbody>
          <tr><td><strong>Jan Board</strong><br/>(Days 1–45)</td><td>Unify Finance–Ops Credit-Note Ledger (NCR); Shadow Co-Pilot + ±15% band on 2 NCR DCs + Q-comm/MT</td><td>40 NCR EVs locked to 4–10 AM Q-comm/curd loops; QR Gate-In live at Ghaziabad &amp; 2 DCs</td><td><strong>Visible Proof:</strong> FVA baseline + ₹22 cr lag exposed + EV uptime log</td></tr>
          <tr><td><strong>90 Days</strong><br/>(NCR Full)</td><td>WhatsApp OCR live for NCR paper dist.; AI-Acceptor + Freshness Bonus pilot; full 4 NCR DCs</td><td>Bimodal Tier 1/2 split + 3PL hybrid trip-floor/backhaul contract live; 150 BLE tags deployed</td><td><strong>NCR Run-Rate:</strong> −25% NCR waste; 3PL backhauls ↑; ≥97% MT/QC fill</td></tr>
          <tr><td><strong>12 Months</strong><br/>(Jaipur + Ludhiana)</td><td>Scale Co-Pilot + OCR + Freshness Bonus to Jaipur (2 DCs) &amp; Ludhiana (3 DCs) via transfer priors</td><td>All 450 BLE tags + Thermal Twin active; empty returns &lt;20%; Solar PPA signed at 2+ plants</td><td><strong>Payback Crossed:</strong> Break-even M9.5; full ₹14.5cr near payback (M13.2)</td></tr>
          <tr><td><strong>24 Months</strong><br/>(Full Network)</td><td>Dynamic inter-DC rebalancing &amp; T-2 channel diversion across all 140k outlets &amp; 2,400 dist.</td><td>Empty returns ≤16%; 3 plants on Solar PPA + Chiller AI; audited ISO-14083 carbon ledger</td><td><strong>Full Impact:</strong> ₹32 cr/yr P&amp;L gain; <strong>−16.2% tCO2e/t</strong> (loan unlocked)</td></tr>
        </tbody>
      </table>
    </div>
    <div class="card" style="padding:8px 14px;">
      <div class="ctitle">Key Execution Risks &amp; Pre-Committed Fallback Plans <span class="badge b-red">Mitigation</span></div>
      <table>
        <thead><tr><th>Risk</th><th>Early Trigger</th><th>Pre-Committed Fallback Plan</th></tr></thead>
        <tbody>
          <tr><td><strong>Paper OCR Adoption Lag</strong></td><td>&lt;60% NCR paper dist. upload slips by D60</td><td>Shift capture to company van-salesmen/ASMs via 1-tap delivery photo + lean on cluster priors</td></tr>
          <tr><td><strong>3PL Backhaul Resistance</strong></td><td>Empty returns stay &gt;25% at M4</td><td>Guarantee return-leg crate/inter-DC loads on dedicated 30% core fleet first before open backhauls</td></tr>
          <tr><td><strong>EV Summer Heat Drain</strong></td><td>NCR EV range drops &gt;25% in May–June</td><td>Restrict EVs strictly to &lt;40 km pre-dawn (4–8 AM) Q-comm drops; shift daytime runs to CNG LCVs</td></tr>
          <tr><td><strong>Distributor Churn Risk</strong></td><td>&gt;2% NCR GT distributor defection threat</td><td>Pause 3-strike step-down; deploy ASM relationship retention + Freshness Bonus credit-line boost</td></tr>
        </tbody>
      </table>
    </div>
  </div>
  {footer(9)}
</div>
""")

# SLIDE 10: BOARD DECISION ASK, GUARDRAIL SCORECARD & THANK YOU
slides_html.append(f"""
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">09 | Final Scorecard, Jan Board Ask &amp; Appendix Index</span><span class="hdr-title">100% Guardrail-Compliant, Defensible &amp; Ready for Jan Board Action</span></div>
    <span class="hdr-tag">Decision Ask &amp; Thank You</span>
  </div>
  <div class="action-bar"><span>Bottom Line for Meera Kapoor &amp; Blue Yonder Panel:</span> Fresh-Chain Co-Pilot turns Harvest Hearth's ₹90 cr expiry bleed into ₹32 cr/yr P&amp;L cash while unlocking the FY29 green loan—with zero ERP rip-and-replace.</div>
  <div class="body">
    <div class="row f1">
      <div class="card f15">
        <div class="ctitle">Guardrail Compliance &amp; Scenario A Scorecard <span class="badge b-green">All Passed</span></div>
        <table>
          <thead><tr><th>Guardrail Area</th><th>Case Constraint</th><th>Scenario A Result</th><th>Safety Margin</th></tr></thead>
          <tbody>
            <tr><td><strong>24m Budget</strong></td><td>≤ ₹18.0 Cr (capex + opex)</td><td><strong>₹14.50 Cr</strong> (₹5.3c + ₹9.2o)</td><td><span class="badge b-green">₹3.50 Cr Buffer</span></td></tr>
            <tr><td><strong>CFO Payback</strong></td><td>≤ 30 Months, P&amp;L traceable</td><td><strong>13.2 Mos</strong> (Break-even M9.5)</td><td><span class="badge b-green">16.8m Early (14.1m Stress)</span></td></tr>
            <tr><td><strong>Service Level</strong></td><td>97% MT &amp; Q-Comm fill rate</td><td><strong>≥ 97.2%</strong> protected</td><td><span class="badge b-green">Hard Optimizer Floor</span></td></tr>
            <tr><td><strong>Emissions Intensity</strong></td><td>−15% tCO2e/t (Plants+Out)</td><td><strong>−16.2%</strong> (1.019 → 0.854)</td><td><span class="badge b-green">+1.2 pp Cushion</span></td></tr>
            <tr><td><strong>Wastage Reduction</strong></td><td>Cut ₹90 cr (7.8% Finance)</td><td><strong>₹34.11 Cr/yr</strong> (7.8%→4.86%)</td><td><span class="badge b-green">−37.9% Wastage</span></td></tr>
            <tr><td><strong>Stakeholder Adoption</strong></td><td>Win Planners, GT, 3PLs</td><td><strong>Glass-box + Acceptor + Backhaul</strong></td><td><span class="badge b-green">Fixes Both Pilot Flaws</span></td></tr>
          </tbody>
        </table>
      </div>
      <div class="col f1">
        <div class="card-navy f1">
          <div class="ctitle">3 Immediate Decisions for Jan Board</div>
          <ul class="tight">
            <li><strong>1. Release ₹4.70 Cr Phase-1 (NCR 6-Mo Budget):</strong> Fund NCR Co-Pilot shadow launch, QR Gate-In, 150 BLE tags &amp; WhatsApp OCR.</li>
            <li><strong>2. Mandate Unified Credit-Note Ledger:</strong> Align Finance (7.8%) &amp; Ops (5.9%) KPIs to Net Realized Sales before Q1 close.</li>
            <li><strong>3. Authorize Commercial Pilot Terms:</strong> Approve NCR Freshness Bonus + 3PL hybrid trip-floor/backhaul contract template.</li>
          </ul>
        </div>
        <div class="card-teal">
          <div class="ctitle">Uncounted Appendix &amp; Live Demo <span class="badge b-teal">Reference</span></div>
          <div style="font-size:11px; line-height:1.38;">
            • <strong>App. A:</strong> Full P&amp;L, 30-Mo Cashflow &amp; 25% Stress Sensitivity<br/>
            • <strong>App. B:</strong> Public Emission Factors (GLEC v3, CEA) &amp; Vendor Cost Sources<br/>
            • <strong>App. C:</strong> Labeled Assumptions &amp; Counterfactual Math Spec<br/>
            • <strong>Dec 12 Final:</strong> Live Interactive NCR Co-Pilot &amp; Bimodal Simulator Demo
          </div>
        </div>
      </div>
    </div>
    <div style="background:linear-gradient(90deg, #0b1f3a 0%, #0f355e 65%, #007f73 100%); color:#fff; border-radius:8px; padding:14px 24px; display:flex; justify-content:space-between; align-items:center;">
      <div>
        <div style="font-size:19px; font-weight:800; letter-spacing:0.3px;">Thank You — Ready for Blue Yonder Panel Q&amp;A</div>
        <div style="font-size:11.5px; color:#cbd5e1; margin-top:2px;">Harvest Hearth Foods | Fresh-Chain Co-Pilot: Cutting Wastage &amp; Emissions Without Losing the Shelf</div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:13px; font-weight:800; color:#5ce1e6;">₹41.24 Cr 30-Mo Net Value</div>
        <div style="font-size:11px; color:#fbd38d;">−19,500 tCO2e/yr | 100% Guardrails Met</div>
      </div>
    </div>
  </div>
  {footer(10)}
</div>
""")

deck_html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Harvest Hearth Foods — Chain Reaction Round 2</title><style>{CSS}</style></head>
<body>{''.join(slides_html)}</body>
</html>"""

with open("chain_reaction_case/deck.html", "w", encoding="utf-8") as f:
    f.write(deck_html)

# APPENDIX HTML (Uncounted separate document for calculations, assumptions & sources)
app_quarters_rows = "".join([
    f"<tr><td>{q['quarter']} (M{q['month_end']})</td><td class='num'>{q['maturity_pct']}%</td><td class='num'>₹{q['spend_cr']:.2f}</td><td class='num'>₹{q['benefit_base_cr']:.2f}</td><td class='num'>₹{q['cum_spend_cr']:.2f}</td><td class='num'>₹{q['cum_benefit_base_cr']:.2f}</td><td class='num'><strong>₹{q['cum_net_base_cr']:.2f}</strong></td><td class='num'>₹{q['cum_net_stress_cr']:.2f}</td></tr>"
    for q in M["quarters"]
])

appendix_html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>Harvest Hearth Foods — Appendix</title><style>{CSS}
.app-tight table {{ font-size: 10.5px; }}
.app-tight th, .app-tight td {{ padding: 3.5px 7px; }}
</style></head>
<body class="app-tight">
<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">Appendix A (Not Counted in 10-Slide Limit)</span><span class="hdr-title">Auditable Financial Model, Quarterly Cashflow &amp; Stress-Test Sensitivity</span></div>
    <span class="hdr-tag">Calculations &amp; P&amp;L Bridge</span>
  </div>
  <div class="action-bar"><span>Methodology:</span> All figures reconcile strictly to Case Brief Exhibits 1–4. P&amp;L savings include a conservative <strong>80% COGS/credit-note realization haircut</strong> on gross wastage avoided.</div>
  <div class="body">
    <div class="row">
      <div class="card f1">
        <div class="ctitle">1. Wastage Recovery Math (Base vs 25% Stress Case)</div>
        <table>
          <thead><tr><th>Wastage Origin (Exh. 3)</th><th class="num">Share</th><th class="num">Base (Cr)</th><th class="num">Base Cut</th><th class="num">Gross Saved</th><th class="num">P&amp;L (80%)</th><th class="num">Stress Cut</th><th class="num">Stress P&amp;L</th></tr></thead>
          <tbody>
            <tr><td>Distributor &amp; Retailer Returns</td><td class="num">47%</td><td class="num">₹42.30</td><td class="num">35%</td><td class="num">₹14.81</td><td class="num">₹11.84</td><td class="num">22%</td><td class="num">₹7.44</td></tr>
            <tr><td>Plant Overproduction</td><td class="num">22%</td><td class="num">₹19.80</td><td class="num">40%</td><td class="num">₹7.92</td><td class="num">₹6.34</td><td class="num">28%</td><td class="num">₹4.44</td></tr>
            <tr><td>DC Ageing &amp; Expiry</td><td class="num">18%</td><td class="num">₹16.20</td><td class="num">45%</td><td class="num">₹7.29</td><td class="num">₹5.83</td><td class="num">30%</td><td class="num">₹3.89</td></tr>
            <tr><td>Transit &amp; Cold-Chain Breaches</td><td class="num">13%</td><td class="num">₹11.70</td><td class="num">35%</td><td class="num">₹4.10</td><td class="num">₹3.28</td><td class="num">22%</td><td class="num">₹2.06</td></tr>
            <tr><td><strong>Subtotal Wastage Avoided</strong></td><td class="num"><strong>100%</strong></td><td class="num"><strong>₹90.00</strong></td><td class="num"><strong>37.9%</strong></td><td class="num"><strong>₹34.11</strong></td><td class="num"><strong>₹27.29</strong></td><td class="num"><strong>24.8%</strong></td><td class="num"><strong>₹17.83</strong></td></tr>
            <tr><td>Net Outbound Freight + SLA Penalty Savings</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">₹4.70</td><td class="num">—</td><td class="num">₹2.40</td></tr>
            <tr><td><strong>Total Steady-State Annual P&amp;L Benefit</strong></td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num">—</td><td class="num"><strong>₹31.99 Cr</strong></td><td class="num">—</td><td class="num"><strong>₹20.23 Cr</strong></td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="card f1">
      <div class="ctitle">2. 30-Month Quarterly Cashflow &amp; Cumulative Payback Schedule (₹ Cr)</div>
      <table>
        <thead><tr><th>Quarter</th><th class="num">Scale Maturity</th><th class="num">Qtr Spend</th><th class="num">Qtr Base Benefit</th><th class="num">Cum Spend</th><th class="num">Cum Base Benefit</th><th class="num">Cum Net (Base)</th><th class="num">Cum Net (Stress)</th></tr></thead>
        <tbody>{app_quarters_rows}</tbody>
      </table>
      <div class="small-note" style="margin-top:6px;">Notes: Regional rollout maturity weights reflect labeled assumption of NCR 48% rev (Q1–Q2), Jaipur 26% (Q3–Q4), Ludhiana 26% (Q5–Q6). Base Break-Even: Month 9.5; Full ₹14.50 Cr Payback: Month 13.2; Stress Break-Even: Month 14.1.</div>
    </div>
  </div>
  <div class="ftr"><span>HARVEST HEARTH FOODS | UNCOUNTED APPENDIX</span><span>Financial &amp; Sensitivity Schedule</span><span>Appendix 1 / 2</span></div>
</div>

<div class="slide">
  <div class="hdr">
    <div class="hdr-left"><span class="hdr-kicker">Appendix B (Not Counted in 10-Slide Limit)</span><span class="hdr-title">Labeled Assumptions, Carbon Benchmarks &amp; Public Data Sources</span></div>
    <span class="hdr-tag">Assumptions &amp; Citations</span>
  </div>
  <div class="action-bar"><span>Transparency Mandate (Section 5):</span> Every missing operational parameter is explicitly labeled below alongside public Indian &amp; international benchmark citations.</div>
  <div class="body">
    <div class="row f1">
      <div class="card f1">
        <div class="ctitle">1. Explicit Labeled Assumptions (Missing Case Parameters)</div>
        <table>
          <thead><tr><th>Parameter</th><th>Assumed Value</th><th>Basis / Rationale</th></tr></thead>
          <tbody>
            <tr><td><strong>Regional Revenue Split</strong></td><td>NCR 48% | Jaipur 26% | Ludhiana 26%</td><td>NCR HQ + dense Q-comm/MT + 40 NCR EVs imply largest single plant hub share</td></tr>
            <tr><td><strong>Blended Realization &amp; Tonnage</strong></td><td>₹115/kg → 100k t sold / 108k t dispatched</td><td>Weighted Indian fresh dairy/bakery/RTC realization; 7.8% waste adds ~8k t dispatched</td></tr>
            <tr><td><strong>P&amp;L Realization Haircut</strong></td><td>80% of gross wastage value</td><td>Accounts for COGS + distributor credit-note value vs gross billing margin</td></tr>
            <tr><td><strong>BLE Tag &amp; Scanner Unit Costs</strong></td><td>BLE ₹1,800/tag; QR rugged phones ₹15k</td><td>Indian enterprise IoT/Android hardware market benchmarks (2025–26)</td></tr>
            <tr><td><strong>WhatsApp OCR &amp; Cloud SaaS</strong></td><td>₹0.60 cr setup + ₹0.60 cr / 24m API/cloud</td><td>~960 paper distributors × ~4 slips/wk (~200k OCR calls/yr + Azure/AWS)</td></tr>
            <tr><td><strong>Open-Access Solar PPA</strong></td><td>Zero upfront capex; ₹0.5–1.0/kWh saving</td><td>Standard Indian Group Captive / Open-Access solar tariff structure (UP/RJ/PB)</td></tr>
          </tbody>
        </table>
      </div>
      <div class="card f1">
        <div class="ctitle">2. Public Carbon Factors &amp; External Data Sources Cited</div>
        <table>
          <thead><tr><th>Source / Standard</th><th>Used For</th><th>Reference Value / Role</th></tr></thead>
          <tbody>
            <tr><td><strong>GLEC Framework v3 / ISO 14083</strong></td><td>Outbound road freight tCO2e/t-km MRV</td><td>Standardizes diesel LCV/MDV vs EV/CNG well-to-wheel intensity accounting</td></tr>
            <tr><td><strong>India GHG Program (WRI / CII)</strong></td><td>Indian commercial diesel emission factor</td><td>~2.68 kg CO2e / litre diesel; LCV/MDV payload load-factor curves</td></tr>
            <tr><td><strong>CEA India CO2 Baseline Database</strong></td><td>Plant Scope 2 grid electricity factor</td><td>~0.716–0.727 tCO2/MWh weighted national grid factor (vs ~0 for Solar PPA)</td></tr>
            <tr><td><strong>IMD (India Meteorological Dept.)</strong></td><td>Heatwave &amp; max-temp demand/spoilage</td><td>District-level daily Tmax &amp; heatwave warnings for curd spikes &amp; EV thermal limits</td></tr>
            <tr><td><strong>Indian Regional Festival Calendars</strong></td><td>Demand surge/dip priors</td><td>Navratri, Shravan, Holi, Diwali fasting/feasting spikes on Paneer &amp; Curd</td></tr>
            <tr><td><strong>Blue Yonder Luminate Benchmarks</strong></td><td>Fresh-food AI ROI &amp; FVA governance</td><td>Typical 25–40% perishables waste reduction when coupled with FVA &amp; FEFO</td></tr>
          </tbody>
        </table>
      </div>
    </div>
    <div class="card-navy" style="padding:10px 16px;">
      <div class="ctitle">3. Mathematical Formulation Summary (Counterfactual RSL-Margin-Carbon Optimizer)</div>
      <div style="font-size:11px; line-height:1.45; color:#e2e8f0;">
        For each DC <em>d</em>, SKU <em>s</em>, channel <em>c</em>, and batch age bucket <em>r</em> (RSL): choose dispatch quantity <em>x<sub>d,s,c,r</sub></em> and vehicle tier <em>v ∈ {{EV-Dawn, LCV, Heavy-Backhaul}}</em> to maximize:
        <strong style="color:#5ce1e6;">Σ [ Margin<sub>s,c</sub> · E[Sold(x)] − CreditNoteCost · E[Expired(x,r)] − TransportCost(v) − λ · CO2e(v, load) ]</strong>
        subject to: (1) <strong>P(FillRate<sub>MT,QC</sub> ≥ 0.97)</strong>, (2) <strong>r ≥ MinAcceptableRSL<sub>c</sub></strong>, (3) <strong>EV Thermal Cap (4–10 AM if T<sub>max</sub> &gt; 40°C)</strong>, and (4) <strong>AI-as-Acceptor band (±15% ASM escalation)</strong>.
      </div>
    </div>
  </div>
  <div class="ftr"><span>HARVEST HEARTH FOODS | UNCOUNTED APPENDIX</span><span>Assumptions, Benchmarks &amp; Mathematical Formulation</span><span>Appendix 2 / 2</span></div>
</div>
</body>
</html>"""

with open("chain_reaction_case/appendix.html", "w", encoding="utf-8") as f:
    f.write(appendix_html)

print("Generated deck.html and appendix.html successfully.")
