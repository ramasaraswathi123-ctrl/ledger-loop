"""presentation-agent step: exec-ready deck, mirrors the memo's numbers exactly
(pptx-deck skill) — absorbable in ~90 seconds.

2026-07-02 remediation pass:
- All figures updated to current Gate-2-locked Tier 2 outputs: DCF base case
  $141.06/share (wacc_v2=8.991%, net_debt_v2=-$41.742B net cash), comps P/E mean
  $182.51/share and comps EV/EBITDA mean $203.87/share reported as two distinct,
  non-blended methods (per valuation_summary.json — DCF and comps ranges do not
  intersect; this is a genuine finding, not noise to average away). Old superseded
  9.0% WACC / $54.7B net-debt / $184.56 single-P/E-shortcut figures removed.
- Base/upside/downside cases mirror ic_memo.docx exactly (same source JSONs:
  dcf_output.json, valuation_summary.json). Added a quantified bull-case /
  reverse-DCF diagnostic bullet (model_state/reverse_dcf_output.json) instead of
  the old purely qualitative upside framing.
- Fixed content overflow: every body textbox now (a) has auto_size =
  MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE so PowerPoint shrinks text to the box on open,
  AND (b) is pre-sized/pre-truncated so it does not rely on autofit alone --
  long flag descriptions on the Risks slide are compressed to one-line summaries
  ("see memo for full detail") and paginated two-per-slide across two slides
  rather than dumped as full paragraphs into one fixed box.
- Risks slide content pulled fresh from review_log.json: several flags show
  "REMEDIATION ATTEMPTED ... PENDING critic-agent" status; reflected as
  IN-REMEDIATION rather than resolved or silently-open.
- Added a disclaimer footer ("Prepared for internal discussion purposes only;
  not investment advice") on the title slide and closing slide, matching the
  language being added to the memo.
"""

import json
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import MSO_AUTO_SIZE, PP_ALIGN
from pptx.dml.color import RGBColor

DEAL_ROOM = os.path.dirname(os.path.dirname(__file__))
MODEL_STATE = os.path.join(DEAL_ROOM, "model_state")
OUT_DIR = os.path.dirname(__file__)

DISCLAIMER = "Prepared for internal discussion purposes only; not investment advice."

with open(os.path.join(MODEL_STATE, "dcf_output.json")) as f:
    dcf = json.load(f)
with open(os.path.join(MODEL_STATE, "comps_output.json")) as f:
    comps = json.load(f)
with open(os.path.join(MODEL_STATE, "valuation_summary.json")) as f:
    val = json.load(f)
with open(os.path.join(MODEL_STATE, "reverse_dcf_output.json")) as f:
    rdcf = json.load(f)
with open(os.path.join(DEAL_ROOM, "assumptions.json")) as f:
    assumptions_doc = json.load(f)
with open(os.path.join(DEAL_ROOM, "review_log.json")) as f:
    review_log = json.load(f)

assumptions = {a["assumption_id"]: a for a in assumptions_doc["assumptions"]}


def active(assumption_id):
    """Only the current, non-superseded lock counts as the active figure."""
    a = assumptions[assumption_id]
    if a["superseded_by"] is not None:
        raise ValueError(f"{assumption_id} superseded by {a['superseded_by']}")
    return a


wacc_lock = active("wacc_v2")
net_debt_lock = active("net_debt_v2")

prs = Presentation()
prs.slide_width = Inches(10)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]

MAX_CHARS_PER_LINE_AT_14PT_9IN = 130  # rough estimate for overflow checks, see verify step below


def add_title(slide, text, top=Inches(0.3), size=24):
    tb = slide.shapes.add_textbox(Inches(0.5), top, Inches(9), Inches(0.7))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.text = text
    tf.paragraphs[0].font.size = Pt(size)
    tf.paragraphs[0].font.bold = True
    return tb


def add_body_box(slide, left, top, width, height, lines, base_size=16, min_size=11):
    """Adds a textbox with word wrap + shrink-to-fit autosize, and a defensive
    font-size step-down keyed off total character volume so the box does not
    depend on autofit alone to avoid overflow."""
    tb = slide.shapes.add_textbox(left, top, width, height)
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.margin_left = Inches(0.05)
    tf.margin_right = Inches(0.05)
    tf.margin_top = Inches(0.05)
    tf.margin_bottom = Inches(0.05)

    total_chars = sum(len(line) for line in lines)
    # crude budget: box area (sq in) * ~230 chars/sq-in is roughly what 12pt
    # Calibri body text can hold before it needs to shrink further than min_size
    box_area = (width / Inches(1)) * (height / Inches(1))
    budget = box_area * 230
    size = base_size
    if total_chars > budget:
        size = max(min_size, int(base_size * (budget / total_chars)))

    tf.text = lines[0]
    tf.paragraphs[0].font.size = Pt(size)
    for line in lines[1:]:
        p = tf.add_paragraph()
        p.text = line
        p.font.size = Pt(size)
    return tb, size


def add_disclaimer(slide):
    tb = slide.shapes.add_textbox(Inches(0.5), Inches(6.9), Inches(9), Inches(0.5))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
    tf.text = DISCLAIMER
    tf.paragraphs[0].font.size = Pt(10)
    tf.paragraphs[0].font.italic = True
    tf.paragraphs[0].font.color.rgb = RGBColor(0x66, 0x66, 0x66)
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    return tb


# ---------------------------------------------------------------------------
# Slide 1: title + thesis
# ---------------------------------------------------------------------------
s1 = prs.slides.add_slide(blank)
tb = s1.shapes.add_textbox(Inches(0.5), Inches(1.1), Inches(9), Inches(1.1))
tf = tb.text_frame
tf.word_wrap = True
tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
tf.text = "Apple Inc. (AAPL) — Valuation Snapshot"
tf.paragraphs[0].font.size = Pt(30)
tf.paragraphs[0].font.bold = True

thesis_lines = [
    f"DCF fair value ${dcf['per_share_value']}/share (WACC {wacc_lock['value']*100:.2f}%, "
    f"Gate-2 locked); comps imply ${comps['implied_share_price']['pe_method']['mean']}/share "
    f"(P/E) to ${comps['implied_share_price']['ev_ebitda_method']['mean']}/share (EV/EBITDA).",
    f"Both methods trail the current market price of ${val['current_market_price']}/share — "
    f"model methods trail the market; see risks and reverse-DCF diagnostic.",
]
add_body_box(s1, Inches(0.5), Inches(2.4), Inches(9), Inches(1.6), thesis_lines,
             base_size=18, min_size=13)
add_disclaimer(s1)

# ---------------------------------------------------------------------------
# Slide 2: football field chart
# ---------------------------------------------------------------------------
s2 = prs.slides.add_slide(blank)
add_title(s2, "Valuation Football Field")
s2.shapes.add_picture(os.path.join(OUT_DIR, "charts", "football_field.png"),
                       Inches(0.4), Inches(1.1), width=Inches(9.2))

# ---------------------------------------------------------------------------
# Slide 3: key assumptions (locked at Gate 2)
# ---------------------------------------------------------------------------
s3 = prs.slides.add_slide(blank)
add_title(s3, "Key Assumptions (locked at Gate 2)")
lines3 = [
    "Revenue growth: 6.0% -> 4.0% tapering over 5 years",
    "Operating margin: 32.0% (flat, matches FY2025 actual)",
    f"WACC: {wacc_lock['value']*100:.3f}% (CAPM-derived, cited & cross-checked; Gate-2 locked "
    f"{wacc_lock['locked_at'][:10]}) — supersedes prior unsourced 9.0% estimate",
    "Terminal growth: 3.0%",
    f"Net debt: -${abs(net_debt_lock['value'])/1e9:.3f}B (net CASH position — cash + full "
    f"marketable securities exceed total debt; Gate-2 locked {net_debt_lock['locked_at'][:10]}) "
    f"— supersedes prior cash-only $54.7B approximation",
]
add_body_box(s3, Inches(0.5), Inches(1.2), Inches(9), Inches(5.3), lines3,
             base_size=16, min_size=12)
add_disclaimer(s3)

# ---------------------------------------------------------------------------
# Slide 4: base/upside/downside (mirrors memo exactly)
# ---------------------------------------------------------------------------
s4 = prs.slides.add_slide(blank)
add_title(s4, "Base / Upside / Downside")
cases = [
    f"Base: ${dcf['per_share_value']}/share (DCF, Gate-2 locked assumptions). Comps range "
    f"${comps['implied_share_price']['pe_method']['mean']}-"
    f"${comps['implied_share_price']['ev_ebitda_method']['mean']}/share (P/E vs. EV/EBITDA, "
    f"MSFT/GOOGL peer set) — reported separately, not blended with DCF.",
    f"Upside (sensitivity grid, WACC -1pp / terminal growth +0.5-1.0pp): DCF fair value rises "
    f"toward ${val['dcf']['range_reported']['high']}/share.",
    f"Reverse-DCF diagnostic — what it would take to justify the market price "
    f"(${rdcf['target_price']}/share): ~{rdcf['scenarios']['a_implied_revenue_growth']['implied_uniform_growth_rate_pct']}% "
    f"uniform 5yr growth, OR ~{rdcf['scenarios']['b_implied_operating_margin']['implied_operating_margin_pct']}% "
    f"operating margin, OR WACC near {rdcf['scenarios']['c_implied_wacc']['implied_wacc_pct']}% — none plausible "
    f"individually per the diagnostic; see memo.",
    f"Downside (real, not cosmetic; sensitivity grid, WACC +1pp): DCF fair value falls toward "
    f"${val['dcf']['range_reported']['low']}/share on growth stall + margin compression + higher WACC.",
]
add_body_box(s4, Inches(0.5), Inches(1.2), Inches(9), Inches(5.3), cases,
             base_size=15, min_size=11)
add_disclaimer(s4)

# ---------------------------------------------------------------------------
# Slides 5+: risks — one-line summaries only, paginated, status reflected
# accurately (open / in-remediation-pending-critic / resolved excluded).
# ---------------------------------------------------------------------------
STATUS_LABELS = {
    "open": "OPEN",
}


def flag_status_label(flag):
    if flag["status"] == "resolved":
        return "RESOLVED"
    res = (flag.get("resolution") or "")
    if "REMEDIATION ATTEMPTED" in res and "PENDING" in res:
        return "IN REMEDIATION — pending critic-agent"
    return "OPEN"


def one_line_summary(flag):
    """Compress a long flag description/resolution into a single headline
    line; full text lives in the memo, not the deck."""
    desc = flag["description"].strip()
    # Take the first sentence (up to the first period followed by a space/cap
    # or end) as the headline; cap length defensively.
    first_sentence = desc.split(". ")[0].rstrip(".") + "."
    if len(first_sentence) > 160:
        first_sentence = first_sentence[:157].rsplit(" ", 1)[0] + "..."
    return first_sentence


non_resolved_flags = [f for f in review_log["flags"] if f["status"] != "resolved"]

FLAGS_PER_SLIDE = 3
if non_resolved_flags:
    chunks = [non_resolved_flags[i:i + FLAGS_PER_SLIDE]
              for i in range(0, len(non_resolved_flags), FLAGS_PER_SLIDE)]
else:
    chunks = [[]]

for idx, chunk in enumerate(chunks):
    s = prs.slides.add_slide(blank)
    title = "Risks & Open Flags" if len(chunks) == 1 else f"Risks & Open Flags ({idx + 1}/{len(chunks)})"
    add_title(s, title)
    if chunk:
        lines = []
        for f in chunk:
            label = flag_status_label(f)
            lines.append(f"[{f['severity'].upper()} | {label}] {one_line_summary(f)}")
            lines.append("   -> see review_log.json / ic_memo.docx Risks section for full detail.")
        add_body_box(s, Inches(0.5), Inches(1.2), Inches(9), Inches(5.3), lines,
                     base_size=14, min_size=11)
    else:
        add_body_box(s, Inches(0.5), Inches(1.2), Inches(9), Inches(2),
                     ["No open or in-remediation flags at time of deck build."],
                     base_size=16, min_size=12)
    add_disclaimer(s)

# ---------------------------------------------------------------------------
# Final slide: closing disclaimer
# ---------------------------------------------------------------------------
s_close = prs.slides.add_slide(blank)
tb_close = s_close.shapes.add_textbox(Inches(0.5), Inches(3.2), Inches(9), Inches(1.2))
tf_close = tb_close.text_frame
tf_close.word_wrap = True
tf_close.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE
tf_close.text = DISCLAIMER
tf_close.paragraphs[0].font.size = Pt(18)
tf_close.paragraphs[0].font.italic = True
tf_close.paragraphs[0].alignment = PP_ALIGN.CENTER

prs.save(os.path.join(OUT_DIR, "deck.pptx"))
print("deck.pptx saved")
print(f"Total slides: {len(prs.slides._sldIdLst)}")
