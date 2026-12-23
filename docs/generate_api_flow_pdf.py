"""
Generate a 6-page Visual API Process Flow PDF (1 API per page, Landscape A4)
=============================================================================
Outputs: genai_chatbot/docs/api_process_flows.pdf

Run from workspace root:
    .\venv\Scripts\python.exe genai_chatbot\docs\generate_api_flow_pdf.py
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

# Page geometry (Landscape A4: 841.89 x 595.28 pt)
PAGE_W, PAGE_H = landscape(A4)
MARGIN_X = 26
CONTENT_W = PAGE_W - 2 * MARGIN_X

# Color palette
NAVY = colors.HexColor("#0F172A")
SLATE_TEXT = colors.HexColor("#1E293B")
MUTED_TEXT = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER_GRAY = colors.HexColor("#CBD5E1")
CODE_BG = colors.HexColor("#0F172A")
CODE_TEXT = colors.HexColor("#E2E8F0")

BLUE_BG = colors.HexColor("#EFF6FF")
BLUE_BORDER = colors.HexColor("#3B82F6")
BLUE_DARK = colors.HexColor("#1E40AF")

INDIGO_BG = colors.HexColor("#EEF2FF")
INDIGO_BORDER = colors.HexColor("#6366F1")
INDIGO_DARK = colors.HexColor("#3730A3")

EMERALD_BG = colors.HexColor("#ECFDF5")
EMERALD_BORDER = colors.HexColor("#10B981")
EMERALD_DARK = colors.HexColor("#065F46")

AMBER_BG = colors.HexColor("#FFFBEB")
AMBER_BORDER = colors.HexColor("#F59E0B")
AMBER_DARK = colors.HexColor("#92400E")

PURPLE_BG = colors.HexColor("#FAF5FF")
PURPLE_BORDER = colors.HexColor("#A855F7")
PURPLE_DARK = colors.HexColor("#6B21A8")

ROSE_BG = colors.HexColor("#FFF1F2")
ROSE_DARK = colors.HexColor("#9F1239")

CYAN_BORDER = colors.HexColor("#06B6D4")


# ==============================================================================
# Drawing Helpers
# ==============================================================================
def wrap_text(text: str, font_name: str, font_size: float, max_width: float) -> list[str]:
    """Wrap text cleanly to fit within max_width points."""
    lines: list[str] = []
    for raw_line in text.split("\n"):
        words = raw_line.split(" ")
        current = ""
        for word in words:
            candidate = word if not current else f"{current} {word}"
            if stringWidth(candidate, font_name, font_size) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current or raw_line == "":
            lines.append(current)
    return lines


def draw_wrapped(
    c: canvas.Canvas,
    text: str,
    x: float,
    y_top: float,
    max_width: float,
    font_name: str = "Helvetica",
    font_size: float = 8.0,
    leading: float = 10.5,
    color=SLATE_TEXT,
    max_lines: int | None = None,
) -> float:
    """Draw wrapped text starting at y_top (top baseline) and return next y."""
    c.setFont(font_name, font_size)
    c.setFillColor(color)
    lines = wrap_text(text, font_name, font_size, max_width)
    if max_lines is not None:
        lines = lines[:max_lines]
    y = y_top
    for line in lines:
        c.drawString(x, y, line)
        y -= leading
    return y


def draw_pill(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    bg_color,
    text_color=colors.white,
    font_size: float = 8.0,
    radius: float = 4.0,
):
    c.saveState()
    c.setFillColor(bg_color)
    c.roundRect(x, y, w, h, radius, stroke=0, fill=1)
    c.setFillColor(text_color)
    c.setFont("Helvetica-Bold", font_size)
    tw = stringWidth(text, "Helvetica-Bold", font_size)
    c.drawString(x + (w - tw) / 2, y + (h - font_size) / 2 + 1.2, text)
    c.restoreState()


def draw_arrow(
    c: canvas.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color=MUTED_TEXT,
    label: str | None = None,
    label_dx: float = 0,
    label_dy: float = 5,
):
    """Draw a crisp vector line with an arrowhead from (x1, y1) to (x2, y2)."""
    import math

    c.saveState()
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(1.4)
    c.line(x1, y1, x2, y2)

    angle = math.atan2(y2 - y1, x2 - x1)
    head_len = 6.5
    head_angle = math.radians(26)
    p1x = x2 - head_len * math.cos(angle - head_angle)
    p1y = y2 - head_len * math.sin(angle - head_angle)
    p2x = x2 - head_len * math.cos(angle + head_angle)
    p2y = y2 - head_len * math.sin(angle + head_angle)

    path = c.beginPath()
    path.moveTo(x2, y2)
    path.lineTo(p1x, p1y)
    path.lineTo(p2x, p2y)
    path.close()
    c.drawPath(path, stroke=0, fill=1)

    if label:
        mx = (x1 + x2) / 2 + label_dx
        my = (y1 + y2) / 2 + label_dy
        c.setFont("Helvetica-Bold", 6.8)
        tw = stringWidth(label, "Helvetica-Bold", 6.8)
        # Small white pill behind arrow label for readability
        c.setFillColor(LIGHT_BG)
        c.rect(mx - tw / 2 - 2, my - 2, tw + 4, 9.5, stroke=0, fill=1)
        c.setFillColor(color)
        c.drawString(mx - tw / 2, my + 0.5, label)
    c.restoreState()


def draw_step_card(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    step_num: str,
    title: str,
    subtitle: str,
    bullets: list[str],
    bg_color,
    border_color,
    title_color,
):
    """Draw a color-coded process flow card with a numbered badge and bullet list."""
    c.saveState()
    # Card background & border
    c.setFillColor(bg_color)
    c.setStrokeColor(border_color)
    c.setLineWidth(1.3)
    c.roundRect(x, y, w, h, 7, stroke=1, fill=1)

    # Top title bar strip
    bar_h = 22
    c.setFillColor(border_color)
    c.roundRect(x, y + h - bar_h, w, bar_h, 7, stroke=0, fill=1)
    c.rect(x, y + h - bar_h, w, 8, stroke=0, fill=1)  # square bottom corners of bar

    # Step number circle
    cx = x + 13
    cy = y + h - bar_h / 2
    c.setFillColor(colors.white)
    c.circle(cx, cy, 7.5, stroke=0, fill=1)
    c.setFillColor(title_color)
    c.setFont("Helvetica-Bold", 7.8)
    nw = stringWidth(step_num, "Helvetica-Bold", 7.8)
    c.drawString(cx - nw / 2, cy - 2.7, step_num)

    # Title in top bar
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(x + 25, y + h - 14.5, title)

    # Subtitle (module/file)
    cur_y = y + h - bar_h - 11
    c.setFillColor(title_color)
    c.setFont("Helvetica-Bold", 7.2)
    c.drawString(x + 8, cur_y, subtitle)
    cur_y -= 11.5

    # Bullets
    for b in bullets:
        if cur_y < y + 8:
            break
        cur_y = draw_wrapped(
            c,
            f"• {b}",
            x + 8,
            cur_y,
            w - 16,
            font_name="Helvetica",
            font_size=7.3,
            leading=9.5,
            color=SLATE_TEXT,
        )
        cur_y -= 1.8

    c.restoreState()


def draw_header_and_footer(
    c: canvas.Canvas,
    page_num: int,
    total_pages: int,
    method: str,
    endpoint: str,
    title: str,
    content_type: str,
    accent_color,
    file_refs: str,
):
    # Top header banner
    banner_y = PAGE_H - 68
    banner_h = 46
    c.saveState()
    c.setFillColor(NAVY)
    c.roundRect(MARGIN_X, banner_y, CONTENT_W, banner_h, 7, stroke=0, fill=1)

    # Left accent stripe
    c.setFillColor(accent_color)
    c.roundRect(MARGIN_X, banner_y, 7, banner_h, 3, stroke=0, fill=1)

    # Method badge
    method_color = BLUE_BORDER if method == "GET" else EMERALD_BORDER
    draw_pill(c, MARGIN_X + 16, banner_y + 13, 44, 20, method, method_color, font_size=9.0)

    # Endpoint path
    c.setFillColor(colors.white)
    c.setFont("Courier-Bold", 14.5)
    c.drawString(MARGIN_X + 68, banner_y + 24, endpoint)

    # Subtitle
    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.setFont("Helvetica", 9.0)
    c.drawString(MARGIN_X + 68, banner_y + 9, title)

    # Right side pills: Content-Type + Page Number
    ct_w = max(92, stringWidth(content_type, "Helvetica-Bold", 7.5) + 18)
    draw_pill(
        c,
        MARGIN_X + CONTENT_W - ct_w - 76,
        banner_y + 14,
        ct_w,
        18,
        content_type,
        colors.HexColor("#334155"),
        colors.HexColor("#F8FAFC"),
        font_size=7.5,
    )
    draw_pill(
        c,
        MARGIN_X + CONTENT_W - 68,
        banner_y + 14,
        58,
        18,
        f"Page {page_num} / {total_pages}",
        accent_color,
        colors.white,
        font_size=7.8,
    )

    # Footer
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(0.7)
    c.line(MARGIN_X, 30, MARGIN_X + CONTENT_W, 30)
    c.setFont("Helvetica", 7.5)
    c.setFillColor(MUTED_TEXT)
    c.drawString(MARGIN_X, 17, "GenAI Multimodal Chatbot  |  FastAPI Backend + Streamlit Frontend Process Flows")
    rw = stringWidth(file_refs, "Helvetica", 7.5)
    c.drawString(MARGIN_X + CONTENT_W - rw, 17, file_refs)
    c.restoreState()


def draw_io_section(
    c: canvas.Canvas,
    input_title: str,
    input_rows: list[tuple[str, str, str]],
    input_sample: str,
    output_rows: list[tuple[str, str, str]],
    output_sample: str,
    status_badges: list[tuple[str, str, colors.Color]],
):
    """Draw the bottom side-by-side INPUTS and OUTPUTS cards cleanly."""
    y_bot = 38
    card_h = 212
    gap = 14
    card_w = (CONTENT_W - gap) / 2
    left_x = MARGIN_X
    right_x = MARGIN_X + card_w + gap

    # ---------------- LEFT CARD: INPUTS ----------------
    _draw_spec_card(
        c,
        x=left_x,
        y=y_bot,
        w=card_w,
        h=card_h,
        header_text=input_title,
        accent=BLUE_BORDER,
        header_bg=BLUE_BG,
        header_fg=BLUE_DARK,
        rows=input_rows,
        sample_label="Sample Request Payload:",
        sample_code=input_sample,
        status_badges=None,
    )

    # ---------------- RIGHT CARD: OUTPUTS ----------------
    _draw_spec_card(
        c,
        x=right_x,
        y=y_bot,
        w=card_w,
        h=card_h,
        header_text="OUTPUTS (JSON Response & HTTP Status Codes)",
        accent=EMERALD_BORDER,
        header_bg=EMERALD_BG,
        header_fg=EMERALD_DARK,
        rows=output_rows,
        sample_label="Sample 200 OK JSON Response:",
        sample_code=output_sample,
        status_badges=status_badges,
    )


def _draw_spec_card(
    c: canvas.Canvas,
    x: float,
    y: float,
    w: float,
    h: float,
    header_text: str,
    accent,
    header_bg,
    header_fg,
    rows: list[tuple[str, str, str]],
    sample_label: str,
    sample_code: str,
    status_badges: list[tuple[str, str, colors.Color]] | None,
):
    c.saveState()
    # Outer container
    c.setFillColor(colors.white)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(1.0)
    c.roundRect(x, y, w, h, 7, stroke=1, fill=1)

    # Header bar
    hdr_h = 22
    c.setFillColor(header_bg)
    c.roundRect(x + 0.5, y + h - hdr_h, w - 1, hdr_h - 0.5, 6.5, stroke=0, fill=1)
    c.setStrokeColor(accent)
    c.setLineWidth(1.4)
    c.line(x, y + h - hdr_h, x + w, y + h - hdr_h)
    c.setFillColor(header_fg)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(x + 10, y + h - 14.5, header_text)

    # Field Table
    cur_y = y + h - hdr_h - 12
    col1_x = x + 10
    col2_x = x + 104
    col3_x = x + 178

    c.setFont("Helvetica-Bold", 7.2)
    c.setFillColor(MUTED_TEXT)
    c.drawString(col1_x, cur_y, "FIELD")
    c.drawString(col2_x, cur_y, "TYPE")
    c.drawString(col3_x, cur_y, "PURPOSE / DEFAULT")
    cur_y -= 4
    c.setStrokeColor(colors.HexColor("#E2E8F0"))
    c.setLineWidth(0.6)
    c.line(x + 8, cur_y, x + w - 8, cur_y)
    cur_y -= 9.5

    for idx, (field_name, field_type, desc) in enumerate(rows):
        if idx % 2 == 1:
            c.setFillColor(LIGHT_BG)
            c.rect(x + 6, cur_y - 3, w - 12, 11.5, stroke=0, fill=1)
        c.setFont("Courier-Bold", 7.1)
        c.setFillColor(NAVY)
        c.drawString(col1_x, cur_y, field_name)
        c.setFont("Helvetica-Bold", 6.9)
        c.setFillColor(header_fg)
        c.drawString(col2_x, cur_y, field_type)
        c.setFont("Helvetica", 7.0)
        c.setFillColor(SLATE_TEXT)
        # Keep single-line crisp descriptions
        desc_text = desc
        max_desc_w = (x + w - 10) - col3_x
        while stringWidth(desc_text, "Helvetica", 7.0) > max_desc_w and len(desc_text) > 10:
            desc_text = desc_text[:-4] + "..."
        c.drawString(col3_x, cur_y, desc_text)
        cur_y -= 11.5

    # Reserve bottom bar if status badges exist
    badges_h = 24 if status_badges else 0

    # Sample code box
    code_top = cur_y - 2
    code_bot = y + 8 + badges_h
    c.setFont("Helvetica-Bold", 7.1)
    c.setFillColor(MUTED_TEXT)
    c.drawString(x + 10, code_top - 4, sample_label)
    box_top = code_top - 10
    box_h = max(36, box_top - code_bot)

    c.setFillColor(CODE_BG)
    c.roundRect(x + 8, code_bot, w - 16, box_h, 5, stroke=0, fill=1)

    c.setFont("Courier", 6.7)
    c.setFillColor(CODE_TEXT)
    line_y = code_bot + box_h - 9.5
    for line in sample_code.strip().split("\n"):
        if line_y < code_bot + 4:
            break
        c.drawString(x + 14, line_y, line[:84])
        line_y -= 7.8

    # Optional HTTP status badges at very bottom of Outputs card
    if status_badges:
        bx = x + 8
        by = y + 7
        for code_str, label_str, badge_col in status_badges:
            text = f"{code_str} {label_str}"
            bw = stringWidth(text, "Helvetica-Bold", 6.6) + 10
            draw_pill(c, bx, by, bw, 14, text, badge_col, colors.white, font_size=6.6, radius=3)
            bx += bw + 5

    c.restoreState()


def draw_flow_container(c: canvas.Canvas, label: str = "END-TO-END VISUAL PROCESS FLOW"):
    """Draw the middle light background box holding the visual flowchart."""
    fy = 260
    fh = 258
    c.saveState()
    c.setFillColor(LIGHT_BG)
    c.setStrokeColor(BORDER_GRAY)
    c.setLineWidth(1.0)
    c.roundRect(MARGIN_X, fy, CONTENT_W, fh, 8, stroke=1, fill=1)
    c.setFont("Helvetica-Bold", 7.8)
    c.setFillColor(MUTED_TEXT)
    c.drawString(MARGIN_X + 12, fy + fh - 14, label)
    c.restoreState()
    return fy, fh


def draw_dual_provider_flow(
    c: canvas.Canvas,
    step1: dict,
    arrow1_label: str,
    step2: dict,
    gemini_step: dict,
    claude_step: dict,
    step4: dict,
):
    """
    Standard 4-column visual architecture diagram with Gemini + Claude branching:
      [1. Frontend] --arrow--> [2. FastAPI Route] --branch--> [3A. Gemini / 3B. Claude] --merge--> [4. Response & Render]
    """
    fy, fh = draw_flow_container(c)
    inner_top = fy + fh - 22
    inner_bot = fy + 12
    inner_h = inner_top - inner_bot  # ~224 pt

    # Column widths & X positions (total CONTENT_W = 789.89)
    c1_x, c1_w = MARGIN_X + 10, 144
    c2_x, c2_w = c1_x + c1_w + 42, 150
    c3_x, c3_w = c2_x + c2_w + 42, 232
    c4_x, c4_w = c3_x + c3_w + 30, 140

    mid_y = inner_bot + inner_h / 2

    # Card 1: Frontend
    card1_h = 158
    card1_y = mid_y - card1_h / 2
    draw_step_card(
        c, c1_x, card1_y, c1_w, card1_h,
        "1", step1["title"], step1["subtitle"], step1["bullets"],
        BLUE_BG, BLUE_BORDER, BLUE_DARK,
    )

    # Card 2: FastAPI Router
    card2_h = 158
    card2_y = mid_y - card2_h / 2
    draw_step_card(
        c, c2_x, card2_y, c2_w, card2_h,
        "2", step2["title"], step2["subtitle"], step2["bullets"],
        INDIGO_BG, INDIGO_BORDER, INDIGO_DARK,
    )

    # Card 3A (Top): Gemini Branch
    branch_gap = 12
    branch_h = (inner_h - branch_gap) / 2  # ~106 pt each
    gem_y = inner_bot + branch_h + branch_gap
    draw_step_card(
        c, c3_x, gem_y, c3_w, branch_h,
        "3A", gemini_step["title"], gemini_step["subtitle"], gemini_step["bullets"],
        EMERALD_BG, EMERALD_BORDER, EMERALD_DARK,
    )

    # Card 3B (Bottom): Claude Branch
    cld_y = inner_bot
    draw_step_card(
        c, c3_x, cld_y, c3_w, branch_h,
        "3B", claude_step["title"], claude_step["subtitle"], claude_step["bullets"],
        AMBER_BG, AMBER_BORDER, AMBER_DARK,
    )

    # Card 4: Response & Render
    card4_h = 158
    card4_y = mid_y - card4_h / 2
    draw_step_card(
        c, c4_x, card4_y, c4_w, card4_h,
        "4", step4["title"], step4["subtitle"], step4["bullets"],
        PURPLE_BG, PURPLE_BORDER, PURPLE_DARK,
    )

    # Arrows
    draw_arrow(c, c1_x + c1_w + 1, mid_y, c2_x - 2, mid_y, BLUE_DARK, label=arrow1_label, label_dy=7)

    # Branching arrows from FastAPI -> Gemini / Claude
    gem_mid_y = gem_y + branch_h / 2
    cld_mid_y = cld_y + branch_h / 2
    draw_arrow(c, c2_x + c2_w + 1, mid_y + 18, c3_x - 2, gem_mid_y, EMERALD_DARK, label="gemini", label_dy=6)
    draw_arrow(c, c2_x + c2_w + 1, mid_y - 18, c3_x - 2, cld_mid_y, AMBER_DARK, label="claude", label_dy=-11)

    # Converging arrows from Gemini / Claude -> Step 4
    draw_arrow(c, c3_x + c3_w + 1, gem_mid_y, c4_x - 2, mid_y + 18, EMERALD_DARK)
    draw_arrow(c, c3_x + c3_w + 1, cld_mid_y, c4_x - 2, mid_y - 18, AMBER_DARK)


# ==============================================================================
# Build Each of the 6 Pages (1 API per Page)
# ==============================================================================
def build_page_1_health(c: canvas.Canvas):
    draw_header_and_footer(
        c, 1, 6, "GET", "/health",
        "System Health Check, Provider API Key Readiness & Default Model Discovery",
        "application/json", BLUE_BORDER,
        "Files: frontend/app.py -> backend/main.py -> backend/config.py",
    )

    # Linear 4-step flowchart
    fy, fh = draw_flow_container(c, "END-TO-END VISUAL PROCESS FLOW  (Startup Handshake)")
    inner_top = fy + fh - 26
    inner_bot = fy + 22
    card_h = inner_top - inner_bot  # ~210 pt -> use comfortable 170 pt centered
    card_h = 172
    card_y = fy + (fh - 14 - card_h) / 2

    gap = 28
    card_w = (CONTENT_W - 24 - 3 * gap) / 4
    xs = [MARGIN_X + 12 + i * (card_w + gap) for i in range(4)]
    mid_y = card_y + card_h / 2

    draw_step_card(
        c, xs[0], card_y, card_w, card_h, "1", "Streamlit Startup", "frontend/app.py",
        [
            "Runs check_backend_health() whenever page loads.",
            "Sends GET {backend_url}/health with 5s timeout.",
            "No API keys or LLM libraries exist in frontend.",
        ],
        BLUE_BG, BLUE_BORDER, BLUE_DARK,
    )
    draw_step_card(
        c, xs[1], card_y, card_w, card_h, "2", "FastAPI Endpoint", "backend/main.py",
        [
            "Route @app.get('/health') executes health_check().",
            "Validated by Pydantic HealthResponse schema.",
            "Zero external LLM API calls (fast & free).",
        ],
        INDIGO_BG, INDIGO_BORDER, INDIGO_DARK,
    )
    draw_step_card(
        c, xs[2], card_y, card_w, card_h, "3", "Config & .env Check", "backend/config.py",
        [
            "Reads genai_chatbot/.env (or parent .env).",
            "Calls is_valid_key() on GOOGLE & ANTHROPIC keys.",
            "Returns booleans only — secrets NEVER leave backend.",
        ],
        EMERALD_BG, EMERALD_BORDER, EMERALD_DARK,
    )
    draw_step_card(
        c, xs[3], card_y, card_w, card_h, "4", "Sidebar UI Update", "frontend/app.py",
        [
            "Shows green 'Backend Connected (/health OK)'.",
            "Pre-fills default model inputs from response.",
            "Warns if chosen provider's key is missing.",
        ],
        PURPLE_BG, PURPLE_BORDER, PURPLE_DARK,
    )

    draw_arrow(c, xs[0] + card_w + 1, mid_y, xs[1] - 2, mid_y, BLUE_DARK, "GET", label_dy=7)
    draw_arrow(c, xs[1] + card_w + 1, mid_y, xs[2] - 2, mid_y, INDIGO_DARK, "inspect", label_dy=7)
    draw_arrow(c, xs[2] + card_w + 1, mid_y, xs[3] - 2, mid_y, EMERALD_DARK, "200 JSON", label_dy=7)

    draw_io_section(
        c,
        input_title="INPUTS (HTTP GET Request)",
        input_rows=[
            ("(none)", "No Body", "GET /health requires no JSON body or query params"),
            ("backend_url", "URL Base", "Default: http://127.0.0.1:8000 (editable in sidebar)"),
            ("timeout", "int (5s)", "Frontend fails fast if uvicorn is not running"),
        ],
        input_sample="""GET /health HTTP/1.1
Host: 127.0.0.1:8000
Accept: application/json

# Equivalent curl test:
curl http://127.0.0.1:8000/health""",
        output_rows=[
            ("status", "str", "Always 'ok' when FastAPI server is healthy"),
            ("providers", "dict[str, bool]", "True if API key is configured & not a placeholder"),
            ("defaults", "dict[str, any]", "Default Gemini/Claude model names & max_tokens"),
        ],
        output_sample="""{
  "status": "ok",
  "providers": { "gemini": true, "claude": false },
  "defaults": {
    "gemini_text_model": "gemini-3.5-flash",
    "gemini_image_model": "gemini-3.1-flash-image",
    "gemini_tts_model": "gemini-3.8-flash-tts",
    "claude_model": "claude-sonnet-5-5", "max_tokens": 1024
  }
}""",
        status_badges=[
            ("200", "Healthy", EMERALD_BORDER),
            ("ConnErr", "Backend Offline", ROSE_DARK),
        ],
    )


def build_page_2_text_to_text(c: canvas.Canvas):
    draw_header_and_footer(
        c, 2, 6, "POST", "/api/text-to-text",
        "Use Case 1 · Multi-Turn Conversational Chatbot with Conversation Memory",
        "application/json", INDIGO_BORDER,
        "Files: frontend/app.py -> backend/main.py -> gemini_service.py / claude_service.py",
    )

    draw_dual_provider_flow(
        c,
        step1={
            "title": "Streamlit Chat UI",
            "subtitle": "frontend/app.py",
            "bullets": [
                "Stores conversation in st.session_state.chat_messages.",
                "Reads user input via st.chat_input().",
                "Sends full message history via post_json().",
            ],
        },
        arrow1_label="POST JSON",
        step2={
            "title": "FastAPI Route",
            "subtitle": "backend/main.py",
            "bullets": [
                "Validates TextToTextRequest (provider, messages, max_tokens).",
                "Rejects empty messages with HTTP 422.",
                "Dispatches to Gemini or Claude service.",
            ],
        },
        gemini_step={
            "title": "Gemini Text Service",
            "subtitle": "gemini_service.text_to_text()",
            "bullets": [
                "Maps role 'assistant' -> 'model' in types.Content list.",
                "Calls client.models.generate_content(model, contents, system_instruction, temp=0.7).",
            ],
        },
        claude_step={
            "title": "Claude Text Service",
            "subtitle": "claude_service.text_to_text()",
            "bullets": [
                "Sends user/assistant messages directly (requires max_tokens).",
                "Calls client.messages.create(model, max_tokens, system, messages) & extracts text blocks.",
            ],
        },
        step4={
            "title": "JSON & Chat Render",
            "subtitle": "TextToTextResponse",
            "bullets": [
                "Returns {provider, model, reply}.",
                "Streamlit renders reply inside st.chat_message('assistant').",
                "Appends reply to session_state for memory.",
            ],
        },
    )

    draw_io_section(
        c,
        input_title="INPUTS (TextToTextRequest · JSON)",
        input_rows=[
            ("provider", "'gemini'|'claude'", "Selected LLM provider (default: 'gemini')"),
            ("model", "str | None", "Optional model override; uses .env default if None"),
            ("messages", "list[ChatMessage]", "Full chat history: [{role: user|assistant, content}]"),
            ("max_tokens", "int (64..8192)", "Max output tokens for Claude (default: 1024)"),
        ],
        input_sample="""{
  "provider": "gemini",
  "model": "gemini-3.5-flash",
  "messages": [
    {"role": "user", "content": "Hi, my name is Priya."},
    {"role": "assistant", "content": "Hello Priya! How can I help?"},
    {"role": "user", "content": "What is my name?"}
  ],
  "max_tokens": 1024
}""",
        output_rows=[
            ("provider", "str", "Provider that generated the answer"),
            ("model", "str", "Exact model ID executed by the backend"),
            ("reply", "str", "Assistant's text response (Markdown supported)"),
        ],
        output_sample="""{
  "provider": "gemini",
  "model": "gemini-3.5-flash",
  "reply": "Your name is Priya!"
}""",
        status_badges=[
            ("200", "OK", EMERALD_BORDER),
            ("400", "Missing Key", AMBER_BORDER),
            ("422", "Invalid Schema", BLUE_BORDER),
            ("500", "SDK Error", ROSE_DARK),
        ],
    )


def build_page_3_text_to_image(c: canvas.Canvas):
    draw_header_and_footer(
        c, 3, 6, "POST", "/api/text-to-image",
        "Use Case 2 · Image Generation (Native PNG via Gemini · Vector SVG via Claude)",
        "application/json", EMERALD_BORDER,
        "Files: frontend/app.py -> backend/main.py -> gemini_service.py / claude_service.py",
    )

    draw_dual_provider_flow(
        c,
        step1={
            "title": "Prompt & Ratio UI",
            "subtitle": "frontend/app.py",
            "bullets": [
                "Collects prompt via st.text_area().",
                "Gemini: lets user choose aspect_ratio (1:1, 16:9, ...).",
                "Sends JSON request via post_json().",
            ],
        },
        arrow1_label="POST JSON",
        step2={
            "title": "FastAPI Route",
            "subtitle": "backend/main.py",
            "bullets": [
                "Validates TextToImageRequest via Pydantic.",
                "Calls provider service & base64-encodes output.",
                "Returns unified JSON for PNG or SVG.",
            ],
        },
        gemini_step={
            "title": "Gemini Image Service",
            "subtitle": "gemini_service.text_to_image()",
            "bullets": [
                "Calls generate_content(response_modalities=['TEXT','IMAGE'], ImageConfig(aspect_ratio)).",
                "Skips thought parts; extracts PNG bytes from inline_data or raises 400 with finish_reason.",
            ],
        },
        claude_step={
            "title": "Claude SVG Service",
            "subtitle": "claude_service.text_to_image()",
            "bullets": [
                "Prompts Claude (no native PNG API) to return clean self-contained <svg>...</svg>.",
                "Extracts SVG via regex & encodes UTF-8 bytes as image/svg+xml.",
            ],
        },
        step4={
            "title": "Image Render & Save",
            "subtitle": "TextToImageResponse",
            "bullets": [
                "Decodes image_base64 back into bytes.",
                "PNG: displays via PIL + st.image().",
                "SVG: renders via components.html() + code viewer + download.",
            ],
        },
    )

    draw_io_section(
        c,
        input_title="INPUTS (TextToImageRequest · JSON)",
        input_rows=[
            ("provider", "'gemini'|'claude'", "Gemini generates PNG; Claude generates SVG"),
            ("model", "str | None", "Default: gemini-3.1-flash-image or claude-sonnet-5-5"),
            ("prompt", "str (min 1 char)", "Visual description of the image to draw"),
            ("aspect_ratio", "str ('1:1')", "Used by Gemini: 1:1, 16:9, 9:16, 4:3, 3:4"),
            ("max_tokens", "int (2048)", "Token budget for Claude SVG markup"),
        ],
        input_sample="""{
  "provider": "gemini",
  "model": "gemini-3.1-flash-image",
  "prompt": "A red coffee mug on a wooden desk, watercolor style",
  "aspect_ratio": "16:9",
  "max_tokens": 2048
}""",
        output_rows=[
            ("provider / model", "str", "Provider and model ID used"),
            ("media_type", "str", "'image/png' (Gemini) or 'image/svg+xml' (Claude)"),
            ("image_base64", "str (base64)", "Base64-encoded PNG or SVG file bytes"),
            ("svg_code", "str | None", "Raw <svg>...</svg> string when provider='claude'"),
        ],
        output_sample="""{
  "provider": "gemini",
  "model": "gemini-3.1-flash-image",
  "media_type": "image/png",
  "image_base64": "iVBORw0KGgoAAAANSUhEUgAA...",
  "svg_code": null
}""",
        status_badges=[
            ("200", "Image Ready", EMERALD_BORDER),
            ("400", "No Image / Filtered", AMBER_BORDER),
            ("422", "Bad Input", BLUE_BORDER),
            ("500", "SDK Error", ROSE_DARK),
        ],
    )


def build_page_4_image_to_text(c: canvas.Canvas):
    draw_header_and_footer(
        c, 4, 6, "POST", "/api/image-to-text",
        "Use Case 3 · Multimodal Vision (Upload an Image & Ask Questions About It)",
        "multipart/form-data", AMBER_BORDER,
        "Files: frontend/app.py -> backend/main.py -> gemini_service.py / claude_service.py",
    )

    draw_dual_provider_flow(
        c,
        step1={
            "title": "Image Uploader UI",
            "subtitle": "frontend/app.py",
            "bullets": [
                "User uploads PNG/JPG/WEBP (+GIF for Claude).",
                "Previews image + captures question text.",
                "Sends file bytes + form fields via post_multipart().",
            ],
        },
        arrow1_label="multipart",
        step2={
            "title": "FastAPI Upload Route",
            "subtitle": "backend/main.py",
            "bullets": [
                "Receives file: UploadFile + Form fields (python-multipart).",
                "Reads raw bytes via await file.read().",
                "Checks file is non-empty, then dispatches.",
            ],
        },
        gemini_step={
            "title": "Gemini Vision Service",
            "subtitle": "gemini_service.image_to_text()",
            "bullets": [
                "Wraps raw bytes in types.Part.from_bytes(data, mime_type).",
                "Calls client.models.generate_content(model, contents=[image_part, question]).",
            ],
        },
        claude_step={
            "title": "Claude Vision Service",
            "subtitle": "claude_service.image_to_text()",
            "bullets": [
                "Normalizes image/jpg -> image/jpeg and base64-encodes bytes.",
                "Sends content=[{type:'image', source:{base64}}, {type:'text', text:question}].",
            ],
        },
        step4={
            "title": "Vision Answer UI",
            "subtitle": "ImageToTextResponse",
            "bullets": [
                "Returns {provider, model, answer}.",
                "Streamlit displays structured Markdown answer below preview.",
            ],
        },
    )

    draw_io_section(
        c,
        input_title="INPUTS (multipart/form-data)",
        input_rows=[
            ("file", "UploadFile (req)", "Binary image file (PNG, JPG, JPEG, WEBP, GIF)"),
            ("question", "Form str", "Prompt about image (default: 'Describe this image...')"),
            ("provider", "Form str", "'gemini' (default) or 'claude'"),
            ("model", "Form str | None", "Optional Vision model override"),
            ("max_tokens", "Form int", "Max output tokens for Claude (default: 1024)"),
        ],
        input_sample="""POST /api/image-to-text  (Content-Type: multipart/form-data)
  file       = (photo.png, <binary bytes>, image/png)
  question   = "List all objects visible in this image."
  provider   = "gemini"
  model      = "gemini-3.5-flash"
  max_tokens = "1024" """,
        output_rows=[
            ("provider", "str", "Provider that analyzed the image"),
            ("model", "str", "Exact Vision model ID executed"),
            ("answer", "str", "Detailed text description or answer to question"),
        ],
        output_sample="""{
  "provider": "gemini",
  "model": "gemini-3.5-flash",
  "answer": "The image shows a wooden desk with a laptop and a coffee mug."
}""",
        status_badges=[
            ("200", "OK", EMERALD_BORDER),
            ("400", "Empty File / Key", AMBER_BORDER),
            ("422", "Missing File", BLUE_BORDER),
            ("500", "Vision Error", ROSE_DARK),
        ],
    )


def build_page_5_speech_to_text(c: canvas.Canvas):
    draw_header_and_footer(
        c, 5, 6, "POST", "/api/speech-to-text",
        "Use Case 4 · Speech Transcription, Summarization & Custom Voice Queries",
        "multipart/form-data", PURPLE_BORDER,
        "Files: frontend/app.py -> backend/main.py -> gemini_service.py / claude_service.py",
    )

    draw_dual_provider_flow(
        c,
        step1={
            "title": "Mic / Audio Upload",
            "subtitle": "frontend/app.py",
            "bullets": [
                "Records WAV via st.audio_input() OR uploads audio file.",
                "Selects preset task OR types a custom query about audio.",
                "Posts audio file + prompt via post_multipart().",
            ],
        },
        arrow1_label="multipart",
        step2={
            "title": "FastAPI Audio Route",
            "subtitle": "backend/main.py",
            "bullets": [
                "Reads audio bytes from UploadFile & detects MIME type.",
                "Receives prompt, transcript_only, provider, model.",
                "Dispatches to Gemini or Claude pipeline.",
            ],
        },
        gemini_step={
            "title": "Gemini Native Audio",
            "subtitle": "gemini_service.speech_to_text()",
            "bullets": [
                "Supports WAV/MP3/M4A/OGG/FLAC natively via types.Part.from_bytes().",
                "Sends [audio_part, prompt] directly to generate_content() in 1 step.",
            ],
        },
        claude_step={
            "title": "Transcribe + Claude",
            "subtitle": "claude_service.speech_to_text()",
            "bullets": [
                "Step A: SpeechRecognition transcribes WAV audio in memory (io.BytesIO).",
                "Step B: Sends 'Instruction: {prompt} + Transcript' to Claude (unless transcript_only).",
            ],
        },
        step4={
            "title": "Transcript & Answer",
            "subtitle": "SpeechToTextResponse",
            "bullets": [
                "Returns {provider, model, transcript, answer}.",
                "Displays transcript (when returned) + final Markdown result.",
            ],
        },
    )

    draw_io_section(
        c,
        input_title="INPUTS (multipart/form-data)",
        input_rows=[
            ("file", "UploadFile (req)", "Recorded WAV or uploaded audio file"),
            ("prompt", "Form str", "Preset task OR user's custom query about the audio"),
            ("transcript_only", "Form bool", "If true on Claude, skips LLM call & returns transcript"),
            ("provider", "Form str", "'gemini' (all audio formats) or 'claude' (WAV)"),
            ("model / max_tokens", "Form str / int", "Optional model override & Claude token limit"),
        ],
        input_sample="""POST /api/speech-to-text  (Content-Type: multipart/form-data)
  file            = (recording.wav, <audio bytes>, audio/wav)
  prompt          = "Translate this speech to Hindi and list action items."
  transcript_only = "false"
  provider        = "gemini"
  model           = "gemini-3.5-flash" """,
        output_rows=[
            ("provider / model", "str", "Provider and model ID used"),
            ("transcript", "str | None", "Raw transcript (populated by Claude pipeline)"),
            ("answer", "str", "Final transcript, summary, or answer to custom query"),
        ],
        output_sample="""{
  "provider": "claude",
  "model": "claude-sonnet-5-5",
  "transcript": "Please schedule the sprint review for Friday at 3 PM.",
  "answer": "Action item: Schedule sprint review for Friday at 3:00 PM."
}""",
        status_badges=[
            ("200", "OK", EMERALD_BORDER),
            ("400", "Unclear Audio / Key", AMBER_BORDER),
            ("422", "Missing File", BLUE_BORDER),
            ("500", "Audio Error", ROSE_DARK),
        ],
    )


def build_page_6_text_to_speech(c: canvas.Canvas):
    draw_header_and_footer(
        c, 6, 6, "POST", "/api/text-to-speech",
        "Use Case 5 · Text to Spoken Audio & Optional Voice Chatbot Reply",
        "application/json", CYAN_BORDER,
        "Files: frontend/app.py -> backend/main.py -> gemini_service.py / claude_service.py",
    )

    draw_dual_provider_flow(
        c,
        step1={
            "title": "TTS & Voice UI",
            "subtitle": "frontend/app.py",
            "bullets": [
                "User enters text + optional 'Ask LLM first' checkbox.",
                "Gemini: pick voice (Kore, Puck, Veda...). Claude: pick language.",
                "Calls post_json('/api/text-to-speech').",
            ],
        },
        arrow1_label="POST JSON",
        step2={
            "title": "FastAPI TTS Route",
            "subtitle": "backend/main.py",
            "bullets": [
                "Validates TextToSpeechRequest via Pydantic.",
                "Base64-encodes output audio bytes into JSON.",
                "Returns BOTH text_spoken AND audio_base64 together.",
            ],
        },
        gemini_step={
            "title": "Gemini Native TTS",
            "subtitle": "gemini_service.text_to_speech()",
            "bullets": [
                "Optional: calls text_model first if ask_llm_first=True.",
                "Calls TTS model on v1beta with response_modalities=['AUDIO'] + SpeechConfig; wraps PCM->WAV.",
            ],
        },
        claude_step={
            "title": "Claude + gTTS Pipeline",
            "subtitle": "claude_service.text_to_speech()",
            "bullets": [
                "Optional: asks Claude for a concise spoken answer first.",
                "Passes text_spoken to gTTS(lang) -> writes MP3 bytes to io.BytesIO.",
            ],
        },
        step4={
            "title": "Audio Player & Save",
            "subtitle": "TextToSpeechResponse",
            "bullets": [
                "Shows LLM text reply if chatbot mode was checked.",
                "Decodes audio_base64 -> plays inline via st.audio().",
                "Offers Download WAV / MP3 button.",
            ],
        },
    )

    draw_io_section(
        c,
        input_title="INPUTS (TextToSpeechRequest · JSON)",
        input_rows=[
            ("provider", "'gemini'|'claude'", "Gemini native WAV TTS or Claude + gTTS MP3"),
            ("text", "str (min 1 char)", "Text to speak aloud (or question if ask_llm_first=true)"),
            ("ask_llm_first", "bool (false)", "If true, LLM answers prompt first, then speaks reply"),
            ("voice_name / lang", "str ('Kore'/'en')", "Gemini voice_name OR gTTS language code"),
            ("tts_model/text_model", "str | None", "Optional model overrides (uses .env defaults)"),
        ],
        input_sample="""{
  "provider": "gemini",
  "text": "Explain FastAPI in two simple sentences.",
  "ask_llm_first": true,
  "voice_name": "Kore",
  "tts_model": "gemini-3.8-flash-tts",
  "text_model": "gemini-3.5-flash"
}""",
        output_rows=[
            ("provider", "str", "Provider that generated the speech"),
            ("text_spoken", "str", "Exact text converted to audio (great for chatbot mode)"),
            ("media_type", "str", "'audio/wav' (Gemini) or 'audio/mpeg' (Claude + gTTS)"),
            ("audio_base64", "str (base64)", "Base64-encoded playable WAV or MP3 audio bytes"),
        ],
        output_sample="""{
  "provider": "gemini",
  "text_spoken": "FastAPI is a fast Python framework for building APIs...",
  "media_type": "audio/wav",
  "audio_base64": "UklGRiQAAABXQVZFZm10IBAAAAABAAEA..."
}""",
        status_badges=[
            ("200", "Audio Ready", EMERALD_BORDER),
            ("400", "Missing Key", AMBER_BORDER),
            ("422", "Empty Text", BLUE_BORDER),
            ("500", "TTS Error", ROSE_DARK),
        ],
    )


def generate_pdf(output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=landscape(A4))
    c.setTitle("GenAI Multimodal Chatbot - API Process Flows")
    c.setAuthor("GenAI Bootcamp")

    pages = [
        build_page_1_health,
        build_page_2_text_to_text,
        build_page_3_text_to_image,
        build_page_4_image_to_text,
        build_page_5_speech_to_text,
        build_page_6_text_to_speech,
    ]
    for idx, builder in enumerate(pages):
        builder(c)
        if idx < len(pages) - 1:
            c.showPage()

    c.save()
    print(f"Generated {len(pages)}-page PDF: {output_path}")


if __name__ == "__main__":
    out_file = Path(__file__).resolve().parent / "api_process_flows.pdf"
    generate_pdf(out_file)
