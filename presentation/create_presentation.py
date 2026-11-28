"""
create_presentation.py
----------------------
Generates a professional hackathon presentation for SmartPark Pro.

Run:  python presentation/create_presentation.py
Output: presentation/SmartPark_Pro_Presentation.pptx
"""

import os

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_DIR = os.path.join(BASE_DIR, "assets")
OUTPUT_FILE = os.path.join(BASE_DIR, "SmartPark_Pro_Presentation.pptx")

# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------
NAVY = RGBColor(0x0B, 0x12, 0x24)
NAVY_2 = RGBColor(0x11, 0x1B, 0x34)
NAVY_3 = RGBColor(0x17, 0x24, 0x4A)
GREEN = RGBColor(0x10, 0xB9, 0x81)
GREEN_DARK = RGBColor(0x04, 0x78, 0x57)
GREEN_LIGHT = RGBColor(0xEC, 0xFD, 0xF5)
RED = RGBColor(0xF4, 0x3F, 0x5E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF4, 0xF7, 0xFB)
MUTED = RGBColor(0x64, 0x74, 0x8B)
SOFT = RGBColor(0xE6, 0xEC, 0xF5)
BLUE = RGBColor(0x25, 0x63, 0xEB)
PURPLE = RGBColor(0x7C, 0x3A, 0xED)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
FONT = "Segoe UI"
MONO = "Consolas"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------
def blank_slide():
    return prs.slides.add_slide(BLANK)


def set_background(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = color


def rect(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_width=0.75):
    shp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
        shp.line.width = Pt(line_width)
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        try:
            shp.adjustments[0] = 0.12
        except (IndexError, AttributeError):
            pass
    return shp


def text(slide, x, y, w, h, value, size=12, color=NAVY, bold=False,
         align=PP_ALIGN.LEFT, font=FONT, valign=MSO_ANCHOR.TOP, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.01)
    tf.margin_bottom = Inches(0.01)
    tf.vertical_anchor = valign
    p = tf.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.12
    run = p.add_run()
    run.text = value
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    return box


def bullets(slide, x, y, w, h, items, size=11.5, color=NAVY, marker="•", gap=7):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    for index, item in enumerate(items):
        p = tf.paragraphs[0] if index == 0 else tf.add_paragraph()
        p.space_after = Pt(gap)
        p.line_spacing = 1.12
        run = p.add_run()
        run.text = f"{marker} {item}"
        run.font.name = FONT
        run.font.size = Pt(size)
        run.font.color.rgb = color
    return box


def header(slide, title, subtitle, kicker="SMARTPARK PRO"):
    set_background(slide, LIGHT)
    rect(slide, 0, 0, 13.333, 0.09, GREEN, shape=MSO_SHAPE.RECTANGLE)
    rect(slide, 0.7, 0.38, 0.06, 0.28, GREEN, shape=MSO_SHAPE.RECTANGLE)
    text(slide, 0.88, 0.36, 6.0, 0.28, kicker.upper(), size=9.5, color=GREEN_DARK, bold=True)
    text(slide, 0.7, 0.68, 11.9, 0.5, title, size=27, color=NAVY, bold=True)
    text(slide, 0.7, 1.19, 11.9, 0.32, subtitle, size=11.5, color=MUTED)


def footer(slide, number):
    rect(slide, 0.7, 7.08, 11.93, 0.012, SOFT, shape=MSO_SHAPE.RECTANGLE)
    text(slide, 0.7, 7.13, 8.0, 0.22, "SmartPark Pro  |  MCA Python Hackathon Project", size=8, color=MUTED)
    text(slide, 11.4, 7.13, 1.23, 0.22, f"{number:02d}", size=8, color=MUTED, align=PP_ALIGN.RIGHT)


def card(slide, x, y, w, h, title, body, accent=GREEN, icon="", title_size=12.5, body_size=10.2):
    rect(slide, x, y, w, h, WHITE, SOFT)
    rect(slide, x, y, 0.055, h, accent, shape=MSO_SHAPE.RECTANGLE)
    if icon:
        rect(slide, x + 0.2, y + 0.2, 0.42, 0.42, accent)
        text(slide, x + 0.2, y + 0.21, 0.42, 0.38, icon, size=13, color=WHITE,
             bold=True, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
        text_x = x + 0.74
    else:
        text_x = x + 0.24
    text(slide, text_x, y + 0.2, w - (text_x - x) - 0.2, 0.35, title,
         size=title_size, color=NAVY, bold=True)
    text(slide, x + 0.24, y + (0.72 if icon else 0.62), w - 0.46,
         h - (0.85 if icon else 0.75), body, size=body_size, color=MUTED)


def table(slide, x, y, w, h, headers, rows, widths=None, header_fill=NAVY,
          font_size=10, header_size=9.5):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    if widths:
        for idx, width in enumerate(widths):
            tbl.columns[idx].width = Inches(width)
    for col in range(len(headers)):
        cell = tbl.cell(0, col)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_fill
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.05)
        tf = cell.text_frame
        tf.clear()
        p = tf.paragraphs[0]
        run = p.add_run()
        run.text = headers[col]
        run.font.name = FONT
        run.font.size = Pt(header_size)
        run.font.bold = True
        run.font.color.rgb = WHITE
    for row_idx, row in enumerate(rows, start=1):
        for col_idx, value in enumerate(row):
            cell = tbl.cell(row_idx, col_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if row_idx % 2 else RGBColor(0xF8, 0xFA, 0xFC)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.05)
            tf = cell.text_frame
            tf.clear()
            p = tf.paragraphs[0]
            run = p.add_run()
            run.text = str(value)
            run.font.name = FONT
            run.font.size = Pt(font_size)
            run.font.color.rgb = NAVY
    return tbl


def picture_cover(slide, filename, x, y, w, h):
    """Add an image cropped to cover the box without distortion."""
    path = os.path.join(ASSET_DIR, filename)
    with Image.open(path) as img:
        img_w, img_h = img.size
    box_ratio = w / h
    img_ratio = img_w / img_h
    left = right = top = bottom = 0.0
    if img_ratio > box_ratio:
        crop = (img_ratio - box_ratio) / (2 * img_ratio)
        left = right = crop
    elif img_ratio < box_ratio:
        crop = (box_ratio - img_ratio) / (2 * box_ratio)
        top = bottom = crop
    pic = slide.shapes.add_picture(path, Inches(x), Inches(y), Inches(w), Inches(h))
    pic.crop_left = left
    pic.crop_right = right
    pic.crop_top = top
    pic.crop_bottom = bottom
    rect(slide, x, y, w, h, WHITE, SOFT, shape=MSO_SHAPE.RECTANGLE, line_width=1.0).fill.background()
    return pic


def code_block(slide, x, y, w, h, lines):
    rect(slide, x, y, w, h, NAVY)
    rect(slide, x, y, w, 0.05, GREEN, shape=MSO_SHAPE.RECTANGLE)
    for index, line in enumerate(lines):
        color = GREEN if line.startswith("#") else RGBColor(0xDB, 0xE4, 0xF0)
        text(slide, x + 0.25, y + 0.24 + index * 0.42, w - 0.45, 0.34, line,
             size=10.5, color=color, font=MONO, bold=line.startswith("#"))


# ===========================================================================
# SLIDE 1 — Title
# ===========================================================================
s = blank_slide()
set_background(s, NAVY)
rect(s, 0, 0, 13.333, 0.12, GREEN, shape=MSO_SHAPE.RECTANGLE)
rect(s, 8.4, -1.2, 6.6, 6.6, NAVY_2)
rect(s, 9.5, 3.2, 5.2, 5.2, NAVY_3)

# Parking motif
for row in range(4):
    for col in range(5):
        used = (row * 5 + col) % 3 == 0
        rect(s, 9.05 + col * 0.68, 1.35 + row * 0.88, 0.5, 0.62,
             RED if used else GREEN, shape=MSO_SHAPE.ROUNDED_RECTANGLE)

rect(s, 0.85, 1.15, 0.8, 0.8, GREEN)
text(s, 0.85, 1.15, 0.8, 0.76, "P", size=30, color=WHITE, bold=True,
     align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
text(s, 1.85, 1.24, 6.0, 0.35, "SMARTPARK PRO", size=13, color=GREEN, bold=True)
text(s, 0.85, 2.25, 8.4, 1.6, "Smart Parking\nManagement System", size=42,
     color=WHITE, bold=True)
text(s, 0.88, 3.85, 7.9, 0.9,
     "Automated slot allocation, intelligent billing and live occupancy analytics — "
     "a complete smart-city parking solution.", size=14, color=RGBColor(0xBE, 0xCD, 0xE2))
rect(s, 0.88, 5.05, 3.5, 0.05, GREEN, shape=MSO_SHAPE.RECTANGLE)
text(s, 0.88, 5.35, 7.0, 0.35, "MCA Python Hackathon Project", size=15, color=WHITE, bold=True)
text(s, 0.88, 5.78, 7.0, 0.3, "Presented by Abhishek Kumar  •  November 2026",
     size=11, color=RGBColor(0x94, 0xA3, 0xB8))
text(s, 0.88, 6.55, 9.0, 0.3, "github.com/6382763323/smartpark-pro",
     size=10.5, color=GREEN, font=MONO)

# ===========================================================================
# SLIDE 2 — Problem
# ===========================================================================
s = blank_slide()
header(s, "The Problem: Parking Is Still Manual", "Why malls and attendants need an intelligent parking system")
card(s, 0.7, 1.85, 5.8, 1.85, "Manual logbooks",
     "Paper entries are slow, error-prone and impossible to analyse in real time.", RED, "1")
card(s, 6.85, 1.85, 5.8, 1.85, "Slot conflicts",
     "Without live status, two vehicles can be sent to the same parking bay.", AMBER, "2")
card(s, 0.7, 4.0, 5.8, 1.85, "Billing mistakes",
     "Manual duration calculation causes undercharging, overcharging and disputes.", PURPLE, "3")
card(s, 6.85, 4.0, 5.8, 1.85, "Zero visibility",
     "Managers cannot see occupancy, revenue or current vehicles at a glance.", BLUE, "4")
rect(s, 0.7, 6.18, 11.95, 0.68, NAVY)
text(s, 0.95, 6.32, 11.5, 0.4,
     "The need: one integrated system that allocates, tracks, bills and reports automatically.",
     size=12.5, color=WHITE, bold=True)
footer(s, 2)

# ===========================================================================
# SLIDE 3 — Solution
# ===========================================================================
s = blank_slide()
header(s, "SmartPark Pro: One Complete Platform", "A database-driven parking command centre for attendants and managers")
solutions = [
    ("Unified Operations", "Entry, exit, billing and history in one dashboard.", GREEN, "A"),
    ("Smart Allocation", "First free slot of the matching type, chosen automatically.", BLUE, "B"),
    ("Instant Billing", "Accurate fee calculation with a ₹100 daily cap.", AMBER, "C"),
    ("Role-Based Access", "Attendant operates; manager monitors read-only.", PURPLE, "D"),
    ("Live Analytics", "Occupancy charts refreshed from SQLite every 15 seconds.", RED, "E"),
    ("Printable Receipts", "Professional billing slip generated at exit.", GREEN_DARK, "F"),
]
for i, (title, body, accent, icon) in enumerate(solutions):
    col, row = i % 3, i // 3
    card(s, 0.7 + col * 4.05, 1.85 + row * 2.25, 3.75, 1.9, title, body, accent, icon)
footer(s, 3)

# ===========================================================================
# SLIDE 4 — Technology stack
# ===========================================================================
s = blank_slide()
header(s, "Technology Stack", "Modern, lightweight and fully open-source — no external services required")
layers = [
    ("Presentation", "HTML5  •  CSS3  •  Bootstrap 5  •  Font Awesome  •  Chart.js  •  JavaScript", BLUE),
    ("Backend", "Python 3  •  Flask  •  Blueprints  •  Flask Sessions  •  Werkzeug Security", GREEN),
    ("Business Logic", "auth.py  •  parking.py  •  billing.py  •  database.py", PURPLE),
    ("Data Layer", "SQLite  •  Parameterised SQL  •  BEGIN IMMEDIATE transactions", AMBER),
]
for idx, (label, detail, color) in enumerate(layers):
    y = 1.85 + idx * 1.22
    rect(s, 0.7, y, 11.95, 0.95, WHITE, SOFT)
    rect(s, 0.7, y, 2.4, 0.95, color)
    text(s, 0.85, y + 0.23, 2.1, 0.45, label, size=12, color=WHITE, bold=True)
    text(s, 3.4, y + 0.25, 9.0, 0.45, detail, size=11.5, color=NAVY)
    if idx < len(layers) - 1:
        text(s, 6.4, y + 0.94, 0.5, 0.3, "▼", size=10, color=GREEN, align=PP_ALIGN.CENTER)
footer(s, 4)

# ===========================================================================
# SLIDE 5 — Architecture
# ===========================================================================
s = blank_slide()
header(s, "System Architecture", "Clean separation between routes, business logic and data")

rect(s, 0.7, 1.9, 6.85, 4.85, WHITE, SOFT)
flow = [
    ("Browser / UI", "Templates + static assets", BLUE),
    ("app.py", "Flask factory & routing", GREEN),
    ("auth.py  |  parking.py  |  billing.py", "Security, operations, fee logic", PURPLE),
    ("database.py", "Connection, schema, seed data", AMBER),
    ("SQLite  smartpark.db", "Users • Slots • Parking records", RED),
]
for idx, (title, body, color) in enumerate(flow):
    y = 2.15 + idx * 0.88
    rect(s, 1.0, y, 6.25, 0.68, RGBColor(0xF8, 0xFA, 0xFC), SOFT)
    rect(s, 1.0, y, 0.07, 0.68, color, shape=MSO_SHAPE.RECTANGLE)
    text(s, 1.22, y + 0.06, 5.85, 0.28, title, size=11.5, color=NAVY, bold=True)
    text(s, 1.22, y + 0.35, 5.85, 0.24, body, size=9.5, color=MUTED)
    if idx < len(flow) - 1:
        text(s, 3.95, y + 0.67, 0.45, 0.24, "▼", size=9, color=GREEN, align=PP_ALIGN.CENTER)

rect(s, 7.85, 1.9, 4.8, 4.85, NAVY)
text(s, 8.12, 2.12, 4.3, 0.35, "PROJECT MODULES", size=11, color=GREEN, bold=True)
tree = [
    "smartpark_pro/",
    "  app.py",
    "  database.py",
    "  auth.py",
    "  parking.py",
    "  billing.py",
    "  templates/  (10 pages)",
    "  static/  (css + js)",
    "  database/  (SQLite)",
    "  test_smoke.py",
]
for idx, line in enumerate(tree):
    text(s, 8.15, 2.62 + idx * 0.36, 4.3, 0.3, line, size=10, font=MONO,
         color=GREEN if idx == 0 else RGBColor(0xD8, 0xE2, 0xF0))
footer(s, 5)

# ===========================================================================
# SLIDE 6 — Roles & security
# ===========================================================================
s = blank_slide()
header(s, "Users, Roles & Security", "Two dashboards, strict server-side permissions, protected sessions")

card(s, 0.7, 1.85, 5.8, 2.15, "Attendant — full operations",
     "Vehicle entry, vehicle exit, slot map, dashboards, history and printable receipts.", GREEN, "A", 13, 11)
card(s, 6.85, 1.85, 5.8, 2.15, "Mall Manager — read-only",
     "Capacity, occupancy, live parked vehicles, charts, slot map and history. Entry and exit routes are blocked.", BLUE, "M", 13, 11)

rect(s, 0.7, 4.28, 11.95, 2.55, WHITE, SOFT)
text(s, 0.95, 4.45, 5.4, 0.3, "SECURITY CONTROLS", size=11, color=GREEN_DARK, bold=True)
bullets(s, 0.95, 4.85, 5.5, 1.7, [
    "PBKDF2-SHA256 password hashing (Werkzeug)",
    "Account locked after 3 failed attempts",
    "Session-based login; logout clears session",
    "Parameterised SQL prevents injection",
], size=10.5)
text(s, 6.85, 4.45, 5.4, 0.3, "DEMO CREDENTIALS", size=11, color=GREEN_DARK, bold=True)
table(s, 6.85, 4.85, 5.5, 1.35, ["Role", "Username", "Password"],
      [["Attendant", "attendant", "attendant123"], ["Manager", "manager", "manager123"]],
      widths=[1.7, 1.8, 2.0], font_size=10, header_size=9.5)
footer(s, 6)

# ===========================================================================
# SLIDE 7 — Entry workflow
# ===========================================================================
s = blank_slide()
header(s, "Vehicle Entry Workflow", "Six guarded steps from registration number to occupied slot")
steps = [
    ("Validate plate", "Registration number is normalised and format-checked.", "1", BLUE),
    ("Duplicate check", "Active records are searched; parked vehicles are rejected.", "2", RED),
    ("Find free slot", "First available bay of the chosen vehicle type is selected.", "3", GREEN),
    ("Reserve atomically", "BEGIN IMMEDIATE locks the database during allocation.", "4", PURPLE),
    ("Save record", "Vehicle, slot and server-generated entry time are stored.", "5", AMBER),
    ("Confirm", "Slot turns red and a success notification appears.", "6", GREEN_DARK),
]
for idx, (title, body, number, accent) in enumerate(steps):
    col, row = idx % 3, idx // 3
    x, y = 0.7 + col * 4.05, 1.85 + row * 2.12
    rect(s, x, y, 3.75, 1.78, WHITE, SOFT)
    rect(s, x + 0.18, y + 0.18, 0.5, 0.5, accent)
    text(s, x + 0.18, y + 0.19, 0.5, 0.46, number, size=15, color=WHITE, bold=True,
         align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.82, y + 0.22, 2.7, 0.34, title, size=12, color=NAVY, bold=True)
    text(s, x + 0.22, y + 0.82, 3.3, 0.72, body, size=10.2, color=MUTED)
rect(s, 0.7, 6.2, 11.95, 0.62, NAVY)
text(s, 0.95, 6.33, 11.5, 0.35,
     "Safety rule: UPDATE ... WHERE status = 'Free' guarantees a slot is never assigned twice.",
     size=11.5, color=WHITE, bold=True)
footer(s, 7)

# ===========================================================================
# SLIDE 8 — Exit workflow
# ===========================================================================
s = blank_slide()
header(s, "Vehicle Exit & Billing Workflow", "Duration-based charges calculated and stored automatically")
steps = [
    ("Identify vehicle", "Registration number is looked up among active sessions.", "1", BLUE),
    ("Set exit time", "Current time is default; manual time supported for testing.", "2", AMBER),
    ("Calculate duration", "Entry-to-exit duration is computed in seconds.", "3", PURPLE),
    ("Apply fee rules", "₹20 first hour, ₹10 extra hour, round up, cap ₹100.", "4", GREEN),
    ("Release slot", "Slot becomes Free and the vehicle number is cleared.", "5", RED),
    ("Generate receipt", "Bill is saved to history and a printable receipt opens.", "6", GREEN_DARK),
]
for idx, (title, body, number, accent) in enumerate(steps):
    col, row = idx % 3, idx // 3
    x, y = 0.7 + col * 4.05, 1.85 + row * 1.95
    rect(s, x, y, 3.75, 1.65, WHITE, SOFT)
    rect(s, x + 0.18, y + 0.18, 0.46, 0.46, accent)
    text(s, x + 0.18, y + 0.19, 0.46, 0.42, number, size=14, color=WHITE, bold=True,
         align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE)
    text(s, x + 0.78, y + 0.2, 2.75, 0.32, title, size=11.5, color=NAVY, bold=True)
    text(s, x + 0.22, y + 0.76, 3.3, 0.7, body, size=10, color=MUTED)
rect(s, 0.7, 5.95, 11.95, 0.85, GREEN_LIGHT, RGBColor(0xA7, 0xF3, 0xD0))
text(s, 0.95, 6.1, 11.5, 0.55,
     "First hour ₹20  •  Each additional hour ₹10  •  Part of an hour = full hour  •  Maximum charge ₹100",
     size=12.5, color=GREEN_DARK, bold=True)
footer(s, 8)

# ===========================================================================
# SLIDE 9 — Billing deep dive
# ===========================================================================
s = blank_slide()
header(s, "Parking Fee Logic", "A transparent, capped formula with real examples")
text(s, 0.7, 1.72, 6.2, 0.32, "CHARGE EXAMPLES", size=10.5, color=GREEN_DARK, bold=True)
table(s, 0.7, 2.08, 6.2, 3.55, ["Parking duration", "Billable hours", "Fee"],
      [["30 minutes", "1", "₹20"], ["1 hour", "1", "₹20"],
       ["1 hour 30 minutes", "2", "₹30"], ["2 hours", "2", "₹30"],
       ["3 hours", "3", "₹40"], ["10 hours", "10 (capped)", "₹100"]],
      widths=[2.9, 1.8, 1.5], font_size=10.5)
text(s, 7.25, 1.72, 5.4, 0.32, "FEE GROWTH BY HOURS", size=10.5, color=GREEN_DARK, bold=True)
chart_data = CategoryChartData()
chart_data.categories = ["1h", "2h", "3h", "4h", "10h"]
chart_data.add_series("Fee (₹)", (20, 30, 40, 50, 100))
chart_shape = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(7.25), Inches(2.08),
                                 Inches(5.35), Inches(3.55), chart_data)
chart = chart_shape.chart
chart.has_legend = False
chart.value_axis.maximum_scale = 110
chart.value_axis.tick_labels.font.size = Pt(9)
chart.category_axis.tick_labels.font.size = Pt(9)
plot = chart.plots[0]
plot.gap_width = 55
plot.has_data_labels = True
plot.data_labels.font.size = Pt(9)
plot.data_labels.font.bold = True
series = plot.series[0]
series.format.fill.solid()
series.format.fill.fore_color.rgb = GREEN
rect(s, 0.7, 5.92, 11.9, 0.95, NAVY)
text(s, 0.95, 6.08, 11.4, 0.6,
     "Fee = min(20 + 10 × (ceil(minutes / 60) − 1), 100)  —  computed in Python (billing.py), never in the template.",
     size=12, color=WHITE, bold=True)
footer(s, 9)

# ===========================================================================
# SLIDE 10 — Attendant dashboard
# ===========================================================================
s = blank_slide()
header(s, "Attendant Dashboard", "A live operations console for the parking floor")
rect(s, 0.7, 1.85, 4.15, 4.95, WHITE, SOFT)
text(s, 0.95, 2.05, 3.7, 0.3, "WHAT THE ATTENDANT SEES", size=10.5, color=GREEN_DARK, bold=True)
bullets(s, 0.95, 2.48, 3.7, 3.9, [
    "Total, free and occupied slots",
    "Count of active parked vehicles",
    "Occupancy percentage with progress bar",
    "Recent vehicle entries and exits",
    "Vehicle activity feed",
    "Quick Entry and Quick Exit buttons",
    "Occupancy and 7-day activity charts",
    "Auto-refreshing statistics",
], size=10.5, gap=8)
picture_cover(s, "02_attendant_dashboard.jpeg", 5.15, 1.85, 7.5, 4.2)
text(s, 5.18, 6.18, 7.4, 0.3, "Live attendant dashboard — all numbers read from SQLite",
     size=9.5, color=MUTED, italic=True)
footer(s, 10)

# ===========================================================================
# SLIDE 11 — Manager dashboard
# ===========================================================================
s = blank_slide()
header(s, "Manager Dashboard", "Executive visibility with strictly read-only access")
rect(s, 0.7, 1.85, 4.15, 4.95, WHITE, SOFT)
text(s, 0.95, 2.05, 3.7, 0.3, "MANAGER VIEW", size=10.5, color=GREEN_DARK, bold=True)
bullets(s, 0.95, 2.48, 3.7, 3.9, [
    "Total parking capacity",
    "Available and occupied slots",
    "Currently parked vehicles",
    "Live occupancy percentage",
    "Currently parked vehicle table",
    "Running parking duration per vehicle",
    "Occupied vs Free doughnut chart",
    "Car vs Bike distribution chart",
], size=10.5, gap=8)
picture_cover(s, "05_manager_dashboard.jpeg", 5.15, 1.85, 7.5, 4.2)
text(s, 5.18, 6.18, 7.4, 0.3, "Manager console — entry and exit routes are blocked server-side",
     size=9.5, color=MUTED, italic=True)
footer(s, 11)

# ===========================================================================
# SLIDE 12 — Visual parking map
# ===========================================================================
s = blank_slide()
header(s, "Visual Parking Map", "Every bay represented as an interactive, colour-coded card")
rect(s, 0.7, 1.85, 4.15, 4.95, WHITE, SOFT)
text(s, 0.95, 2.05, 3.7, 0.3, "HIGHLIGHTS", size=10.5, color=GREEN_DARK, bold=True)
bullets(s, 0.95, 2.48, 3.7, 3.9, [
    "Green card = free, red card = occupied",
    "Vehicle number printed inside occupied bays",
    "Separate car and bike zones",
    "Filter chips: All, Free, Occupied, Cars, Bikes",
    "Click a slot to open live details",
    "Details table mirrors the visual map",
    "Status updates after every entry and exit",
    "Compact overview grid on the dashboard",
], size=10.5, gap=8)
picture_cover(s, "03_parking_slots.jpeg", 5.15, 1.85, 7.5, 4.2)
text(s, 5.18, 6.18, 7.4, 0.3, "Clickable slot cards with instant filtering and detail modal",
     size=9.5, color=MUTED, italic=True)
footer(s, 12)

# ===========================================================================
# SLIDE 13 — History & receipt
# ===========================================================================
s = blank_slide()
header(s, "Parking History & Receipt", "Complete audit trail and a professional printable bill")
rect(s, 0.7, 1.85, 4.15, 4.95, WHITE, SOFT)
text(s, 0.95, 2.05, 3.7, 0.3, "HISTORY PAGE", size=10.5, color=GREEN_DARK, bold=True)
bullets(s, 0.95, 2.48, 3.7, 3.2, [
    "All completed transactions",
    "Search by vehicle number",
    "Filter by vehicle type and date",
    "Sort by time, vehicle or amount",
    "Revenue and trip summary",
    "Receipt link for every record",
], size=10.5, gap=8)
text(s, 0.95, 5.82, 3.7, 0.65, "RECEIPT INCLUDES", size=10.5, color=GREEN_DARK, bold=True)
text(s, 0.95, 6.12, 3.7, 0.5,
     "Vehicle, slot, entry/exit time, duration, fee and payment status.",
     size=10, color=MUTED)
picture_cover(s, "04_receipt.jpeg", 5.15, 1.85, 7.5, 4.2)
text(s, 5.18, 6.18, 7.4, 0.3, "Print-ready receipt generated immediately after exit",
     size=9.5, color=MUTED, italic=True)
footer(s, 13)

# ===========================================================================
# SLIDE 14 — Smart features
# ===========================================================================
s = blank_slide()
header(s, "What Makes It Stand Out", "Creative features built into the working application")
features = [
    ("Live Occupancy", "Stats polled every 15 s from /api/stats.", GREEN),
    ("Smart Allocation", "First matching free slot, chosen automatically.", BLUE),
    ("Visual Parking Map", "Interactive cards with colour-coded status.", RED),
    ("Occupancy Progress", "Live percentage bar on both dashboards.", AMBER),
    ("Printable Receipt", "One-click browser print with print CSS.", PURPLE),
    ("Smart Notifications", "Styled success and error flash messages.", GREEN_DARK),
    ("Responsive Design", "Desktop, laptop and mobile friendly layout.", BLUE),
    ("Transaction Safety", "SQLite write locks prevent double allocation.", RED),
]
for idx, (title, body, accent) in enumerate(features):
    col, row = idx % 4, idx // 4
    card(s, 0.7 + col * 3.02, 1.85 + row * 2.3, 2.75, 1.95, title, body, accent,
         title_size=11.5, body_size=9.8)
footer(s, 14)

# ===========================================================================
# SLIDE 15 — Testing
# ===========================================================================
s = blank_slide()
header(s, "Testing & Validation", "All required scenarios tested; automated smoke suite passes")
rect(s, 0.7, 1.85, 5.8, 4.85, WHITE, SOFT)
text(s, 0.95, 2.05, 5.3, 0.32, "FUNCTIONAL SCENARIOS VERIFIED", size=10.5, color=GREEN_DARK, bold=True)
bullets(s, 0.95, 2.45, 5.3, 4.0, [
    "Correct and incorrect login credentials",
    "Lockout after 3 failed attempts",
    "Logout destroys session and blocks pages",
    "Car and bike entry with correct slot type",
    "Duplicate vehicle entry rejected",
    "Full-zone entry correctly rejected",
    "Exit billing and ₹100 cap verified",
    "Slot released after exit",
], size=10.5, marker="✓", gap=8)
rect(s, 6.85, 1.85, 5.8, 4.85, WHITE, SOFT)
text(s, 7.1, 2.05, 5.3, 0.32, "FURTHER CHECKS", size=10.5, color=GREEN_DARK, bold=True)
bullets(s, 7.1, 2.45, 5.3, 4.0, [
    "Attendant dashboard statistics from SQLite",
    "Manager dashboard statistics verified",
    "Manager cannot access entry or exit routes",
    "Parking history search, filter and sort",
    "Fee unit tests: 30 m → ₹20, 1.5 h → ₹30",
    "10-hour parking capped at ₹100",
    "Every page rendered without server errors",
    "Browser walkthrough with zero console errors",
], size=10.5, marker="✓", gap=8)
rect(s, 0.7, 6.13, 11.95, 0.68, GREEN_LIGHT, RGBColor(0xA7, 0xF3, 0xD0))
text(s, 0.95, 6.27, 11.5, 0.4,
     "python test_smoke.py  →  3 test groups, 16+ assertions, all passing.",
     size=12, color=GREEN_DARK, bold=True)
footer(s, 15)

# ===========================================================================
# SLIDE 16 — Run & demo
# ===========================================================================
s = blank_slide()
header(s, "How to Run & Demo Credentials", "Ready in under a minute from the VS Code terminal")
code_block(s, 0.7, 1.85, 6.15, 4.95, [
    "# 1. Open the smartpark_pro folder",
    "python -m venv .venv",
    ".\\.venv\\Scripts\\Activate.ps1",
    "",
    "# 2. Install dependencies",
    "pip install -r requirements.txt",
    "",
    "# 3. Start the application",
    "python app.py",
    "",
    "# 4. Open in browser",
    "http://127.0.0.1:5000",
    "",
    "# Optional: custom port / unlock account",
    "python app.py --port 5001",
    "python app.py --unlock attendant",
])
rect(s, 7.15, 1.85, 5.5, 2.3, WHITE, SOFT)
text(s, 7.4, 2.05, 5.0, 0.3, "DEMO LOGIN", size=10.5, color=GREEN_DARK, bold=True)
table(s, 7.4, 2.45, 5.0, 1.4, ["Role", "Username", "Password"],
      [["Attendant", "attendant", "attendant123"], ["Manager", "manager", "manager123"]],
      widths=[1.55, 1.6, 1.85], font_size=10)
rect(s, 7.15, 4.4, 5.5, 2.4, NAVY)
text(s, 7.4, 4.65, 5.0, 0.3, "SOURCE CODE", size=10.5, color=GREEN, bold=True)
text(s, 7.4, 5.1, 5.0, 0.75, "github.com/6382763323/smartpark-pro",
     size=13, color=WHITE, bold=True, font=MONO)
text(s, 7.4, 6.05, 5.0, 0.5,
     "SQLite database and 20 demo slots are created automatically on first run.",
     size=10, color=RGBColor(0xBE, 0xCD, 0xE2))
footer(s, 16)

# ===========================================================================
# SLIDE 17 — Closing
# ===========================================================================
s = blank_slide()
set_background(s, NAVY)
rect(s, 0, 0, 13.333, 0.12, GREEN, shape=MSO_SHAPE.RECTANGLE)
rect(s, 9.2, 0.9, 4.8, 4.8, NAVY_2)
for row in range(4):
    for col in range(4):
        used = (row + col) % 3 == 0
        rect(s, 9.55 + col * 0.95, 1.5 + row * 1.0, 0.68, 0.72,
             RED if used else GREEN)
text(s, 0.9, 1.5, 8.2, 0.35, "IN SUMMARY", size=12, color=GREEN, bold=True)
text(s, 0.9, 2.0, 8.2, 1.0, "Thank You", size=46, color=WHITE, bold=True)
text(s, 0.9, 3.2, 8.0, 1.4,
     "SmartPark Pro turns manual parking into an automated, data-driven "
     "operation — with live visibility, correct billing and role-based control.",
     size=15, color=RGBColor(0xBE, 0xCD, 0xE2))
rect(s, 0.9, 4.85, 4.8, 0.05, GREEN, shape=MSO_SHAPE.RECTANGLE)
bullets(s, 0.9, 5.15, 7.8, 1.2, [
    "Fully functional Flask + SQLite web application",
    "Hackathon-ready demo with automated tests",
], size=12, color=WHITE, marker="✓", gap=8)
text(s, 0.9, 6.55, 8.0, 0.35, "Questions & demonstrations welcome",
     size=13, color=GREEN, bold=True)
text(s, 0.9, 6.95, 8.0, 0.3, "github.com/6382763323/smartpark-pro",
     size=10, color=RGBColor(0x94, 0xA3, 0xB8), font=MONO)


# ---------------------------------------------------------------------------
# Save
# ---------------------------------------------------------------------------
prs.save(OUTPUT_FILE)
print(f"Presentation created: {OUTPUT_FILE}")
print(f"Slides: {len(prs.slides)}")
