"""
Generate a 6-page Visual Function Call & Response Sequence Diagram PDF
======================================================================
1 API per page (Landscape A4), tracing every function call (->) and
return/response (<--) across User, Streamlit Frontend, FastAPI Backend,
Provider Services (Gemini & Claude), and External SDKs.

Outputs: genai_chatbot/docs/api_function_call_sequences.pdf

Run from workspace root:
    .\venv\Scripts\python.exe genai_chatbot\docs\generate_sequence_pdf.py
"""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen import canvas

PAGE_W, PAGE_H = landscape(A4)  # 841.89 x 595.28 pt
MARGIN_X = 22
CONTENT_W = PAGE_W - 2 * MARGIN_X

# Palette
NAVY = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#334155")
MUTED = colors.HexColor("#475569")
LIGHT_BG = colors.HexColor("#F8FAFC")
BORDER = colors.HexColor("#CBD5E1")

ACTOR_SLATE = colors.HexColor("#475569")
ACTOR_BLUE = colors.HexColor("#2563EB")
ACTOR_INDIGO = colors.HexColor("#4F46E5")
ACTOR_EMERALD = colors.HexColor("#059669")
ACTOR_AMBER = colors.HexColor("#D97706")
ACTOR_PURPLE = colors.HexColor("#7C3AED")
ACTOR_CYAN = colors.HexColor("#0891B2")

CALL_BLUE = colors.HexColor("#1D4ED8")
RET_PURPLE = colors.HexColor("#6D28D9")
GEM_GREEN = colors.HexColor("#047857")
GEM_BG = colors.HexColor("#ECFDF5")
CLD_ORANGE = colors.HexColor("#B45309")
CLD_BG = colors.HexColor("#FFFBEB")
SELF_INDIGO = colors.HexColor("#4338CA")
ROSE = colors.HexColor("#BE123C")


def draw_pill(c, x, y, w, h, text, bg, fg=colors.white, fs=7.6, r=4.0):
    c.saveState()
    c.setFillColor(bg)
    c.roundRect(x, y, w, h, r, stroke=0, fill=1)
    c.setFillColor(fg)
    c.setFont("Helvetica-Bold", fs)
    tw = stringWidth(text, "Helvetica-Bold", fs)
    c.drawString(x + (w - tw) / 2, y + (h - fs) / 2 + 1.2, text)
    c.restoreState()


def draw_header(c, page_num, total_pages, method, endpoint, subtitle, accent):
    banner_y = PAGE_H - 60
    banner_h = 40
    c.saveState()
    c.setFillColor(NAVY)
    c.roundRect(MARGIN_X, banner_y, CONTENT_W, banner_h, 7, stroke=0, fill=1)
    c.setFillColor(accent)
    c.roundRect(MARGIN_X, banner_y, 7, banner_h, 3, stroke=0, fill=1)

    m_col = ACTOR_BLUE if method == "GET" else ACTOR_EMERALD
    draw_pill(c, MARGIN_X + 15, banner_y + 10, 42, 20, method, m_col, fs=8.8)

    c.setFillColor(colors.white)
    c.setFont("Courier-Bold", 13.8)
    c.drawString(MARGIN_X + 66, banner_y + 21, endpoint)

    c.setFillColor(colors.HexColor("#CBD5E1"))
    c.setFont("Helvetica", 8.5)
    c.drawString(MARGIN_X + 66, banner_y + 7.5, subtitle)

    draw_pill(c, MARGIN_X + CONTENT_W - 208, banner_y + 11, 136, 18, "Function Call & Return Sequence", colors.HexColor("#334155"), fs=7.2)
    draw_pill(c, MARGIN_X + CONTENT_W - 64, banner_y + 11, 54, 18, f"Page {page_num} / {total_pages}", accent, fs=7.6)
    c.restoreState()


def draw_footer(c, error_summary: str, file_refs: str):
    c.saveState()
    strip_y = 32
    strip_h = 33
    c.setFillColor(LIGHT_BG)
    c.setStrokeColor(BORDER)
    c.setLineWidth(0.9)
    c.roundRect(MARGIN_X, strip_y, CONTENT_W, strip_h, 6, stroke=1, fill=1)

    lx = MARGIN_X + 12
    ly = strip_y + 16
    c.setFont("Helvetica-Bold", 7.1)
    c.setFillColor(NAVY)
    c.drawString(lx, ly + 4, "LEGEND:")

    lx += 44
    c.setStrokeColor(CALL_BLUE)
    c.setLineWidth(1.5)
    c.line(lx, ly + 6.5, lx + 22, ly + 6.5)
    c.setFillColor(CALL_BLUE)
    p = c.beginPath()
    p.moveTo(lx + 24, ly + 6.5)
    p.lineTo(lx + 19, ly + 9.2)
    p.lineTo(lx + 19, ly + 3.8)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setFont("Helvetica", 6.9)
    c.setFillColor(SLATE)
    c.drawString(lx + 28, ly + 4, "Function Call / HTTP Request")

    lx += 138
    c.saveState()
    c.setStrokeColor(RET_PURPLE)
    c.setDash(3, 2)
    c.setLineWidth(1.4)
    c.line(lx, ly + 6.5, lx + 22, ly + 6.5)
    c.restoreState()
    c.setFillColor(RET_PURPLE)
    p = c.beginPath()
    p.moveTo(lx - 2, ly + 6.5)
    p.lineTo(lx + 3, ly + 9.2)
    p.lineTo(lx + 3, ly + 3.8)
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.setFont("Helvetica", 6.9)
    c.setFillColor(SLATE)
    c.drawString(lx + 27, ly + 4, "Return Value / HTTP Response")

    lx += 142
    c.setStrokeColor(SELF_INDIGO)
    c.setLineWidth(1.2)
    c.roundRect(lx, ly + 2.5, 14, 8, 2, stroke=1, fill=0)
    c.setFillColor(SLATE)
    c.drawString(lx + 18, ly + 4, "Internal Helper / Validation")

    c.setFont("Helvetica-Bold", 6.9)
    c.setFillColor(ROSE)
    c.drawString(MARGIN_X + 12, strip_y + 5.5, "ERROR PATHS:")
    c.setFont("Helvetica", 6.9)
    c.setFillColor(SLATE)
    c.drawString(MARGIN_X + 74, strip_y + 5.5, error_summary)

    c.setStrokeColor(BORDER)
    c.setLineWidth(0.6)
    c.line(MARGIN_X, 24, MARGIN_X + CONTENT_W, 24)
    c.setFont("Helvetica", 7.1)
    c.setFillColor(MUTED)
    c.drawString(MARGIN_X, 12, "GenAI Multimodal Chatbot  |  Detailed Step-by-Step Function Call & Response Diagrams")
    rw = stringWidth(file_refs, "Helvetica", 7.1)
    c.drawString(MARGIN_X + CONTENT_W - rw, 12, file_refs)
    c.restoreState()


class SequenceDiagram:
    """Draws crisp UML-style vertical lifelines, branch bands, call arrows, return arrows, and self-calls."""

    def __init__(self, c: canvas.Canvas, actors: list[tuple[str, str, colors.Color]]):
        self.c = c
        self.actors = actors
        self.n = len(actors)
        self.top_y = PAGE_H - 72       # Top of actor boxes (523)
        self.box_h = 30
        self.life_top = self.top_y - self.box_h
        self.life_bot = 74
        # Distribute lifelines across full width with clean margins
        pad = 64 if self.n == 5 else 82
        usable = CONTENT_W - 2 * pad
        step = usable / (self.n - 1)
        self.xs = [MARGIN_X + pad + i * step for i in range(self.n)]
        self.lane_w = step

    def draw_backdrop(self):
        c = self.c
        c.saveState()
        c.setFillColor(colors.white)
        c.setStrokeColor(BORDER)
        c.setLineWidth(0.9)
        c.roundRect(MARGIN_X, self.life_bot - 4, CONTENT_W, self.top_y - self.life_bot + 10, 7, stroke=1, fill=1)
        c.restoreState()

    def draw_lifelines_and_actors(self):
        c = self.c
        c.saveState()
        box_w = min(144, self.lane_w - 14)
        for i, (name, sub, col) in enumerate(self.actors):
            cx = self.xs[i]
            c.saveState()
            c.setStrokeColor(colors.HexColor("#CBD5E1"))
            c.setDash(4, 3)
            c.setLineWidth(1.1)
            c.line(cx, self.life_top, cx, self.life_bot + 4)
            c.restoreState()

            bx = cx - box_w / 2
            by = self.life_top
            c.setFillColor(col)
            c.roundRect(bx, by, box_w, self.box_h, 5, stroke=0, fill=1)
            c.setFillColor(colors.white)
            c.setFont("Helvetica-Bold", 8.0)
            nw = stringWidth(name, "Helvetica-Bold", 8.0)
            c.drawString(cx - nw / 2, by + 16.5, name)
            c.setFont("Courier", 6.4)
            c.setFillColor(colors.HexColor("#F1F5F9"))
            sw = stringWidth(sub, "Courier", 6.4)
            c.drawString(cx - sw / 2, by + 5.5, sub)
        c.restoreState()

    def draw_branch_bg(self, y_top: float, y_bot: float, from_actor: int, to_actor: int, bg_color, border_color):
        """Draw the shaded branch box BEHIND lifelines and activation bars."""
        c = self.c
        x1 = self.xs[from_actor] - 14
        x2 = MARGIN_X + CONTENT_W - 10
        c.saveState()
        c.setFillColor(bg_color)
        c.setStrokeColor(border_color)
        c.setLineWidth(1.0)
        c.roundRect(x1, y_bot, x2 - x1, y_top - y_bot, 5, stroke=1, fill=1)
        c.restoreState()

    def draw_branch_tag(self, y_top: float, from_actor: int, tag: str, border_color):
        """Draw the branch label pill ON TOP of activation bars, cleanly right-aligned to the top-right corner."""
        x2 = MARGIN_X + CONTENT_W - 14
        tw = stringWidth(tag, "Helvetica-Bold", 6.7) + 12
        draw_pill(self.c, x2 - tw, y_top - 13.5, tw, 12, tag, border_color, fs=6.7, r=3)

    def draw_activation(self, actor_idx: int, y_top: float, y_bot: float, col):
        c = self.c
        cx = self.xs[actor_idx]
        c.saveState()
        c.setFillColor(colors.white)
        c.setStrokeColor(col)
        c.setLineWidth(1.2)
        c.rect(cx - 4, y_bot, 8, y_top - y_bot, stroke=1, fill=1)
        c.restoreState()

    def draw_msg(
        self,
        y: float,
        src: int,
        dst: int,
        step_label: str,
        fn_text: str,
        detail_text: str = "",
        is_return: bool = False,
        color=None,
        bg_halo=colors.white,
    ):
        """Draw a horizontal call (solid) or return (dashed) arrow with zero-clipping typography."""
        c = self.c
        if color is None:
            color = RET_PURPLE if is_return else CALL_BLUE

        x1 = self.xs[src] + (5 if dst > src else -5)
        x2 = self.xs[dst] + (-5 if dst > src else 5)

        c.saveState()
        c.setStrokeColor(color)
        c.setFillColor(color)
        c.setLineWidth(1.35)
        if is_return:
            c.setDash(4, 2.5)
        c.line(x1, y, x2, y)
        c.setDash()

        direction = 1 if x2 > x1 else -1
        p = c.beginPath()
        p.moveTo(x2, y)
        p.lineTo(x2 - direction * 6.2, y + 3.1)
        p.lineTo(x2 - direction * 6.2, y - 3.1)
        p.close()
        c.drawPath(p, stroke=0, fill=1)

        left_x = min(x1, x2)
        span_w = abs(x2 - x1)
        pad_x = left_x + 6

        # Step badge circle
        badge_r = 6.3
        bx = pad_x + badge_r
        by = y + 8.8
        c.setFillColor(color)
        c.circle(bx, by, badge_r, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 6.1)
        sw = stringWidth(step_label, "Helvetica-Bold", 6.1)
        c.drawString(bx - sw / 2, by - 2.1, step_label)

        # Auto-fit font slightly if needed so text is NEVER truncated with "..."
        fn_x = bx + badge_r + 4
        max_fn_w = span_w - 22
        fn_fs = 6.6
        while stringWidth(fn_text, "Courier-Bold", fn_fs) > max_fn_w and fn_fs > 5.4:
            fn_fs -= 0.2
        fn_w = stringWidth(fn_text, "Courier-Bold", fn_fs)
        c.setFillColor(bg_halo)
        c.rect(fn_x - 1.5, y + 4.0, fn_w + 3, 9.2, stroke=0, fill=1)
        c.setFont("Courier-Bold", fn_fs)
        c.setFillColor(NAVY if not is_return else color)
        c.drawString(fn_x, y + 6.2, fn_text)

        if detail_text:
            det_x = left_x + 8
            max_det_w = span_w - 14
            det_fs = 6.2
            while stringWidth(detail_text, "Helvetica", det_fs) > max_det_w and det_fs > 5.2:
                det_fs -= 0.2
            det_w = stringWidth(detail_text, "Helvetica", det_fs)
            c.setFillColor(bg_halo)
            c.rect(det_x - 1.5, y - 9.4, det_w + 3, 7.6, stroke=0, fill=1)
            c.setFont("Helvetica", det_fs)
            c.setFillColor(MUTED)
            c.drawString(det_x, y - 7.8, detail_text)

        c.restoreState()

    def draw_self_step(
        self,
        y: float,
        actor_idx: int,
        step_label: str,
        fn_text: str,
        detail_text: str = "",
        color=SELF_INDIGO,
        side: str = "right",
    ):
        """Draw a compact self-call box/loop on a single lifeline."""
        c = self.c
        cx = self.xs[actor_idx]
        c.saveState()
        c.setStrokeColor(color)
        c.setLineWidth(1.15)

        loop_w = 16
        fn_w = stringWidth(fn_text, "Courier-Bold", 6.6)
        det_w = stringWidth(detail_text, "Helvetica", 6.2) if detail_text else 0
        box_w = max(fn_w, det_w) + 24

        if side == "right":
            x_start = cx + 4
            c.line(x_start, y + 5.5, x_start + loop_w, y + 5.5)
            c.line(x_start + loop_w, y + 5.5, x_start + loop_w, y - 5.5)
            c.line(x_start + loop_w, y - 5.5, x_start, y - 5.5)
            c.setFillColor(color)
            p = c.beginPath()
            p.moveTo(x_start, y - 5.5)
            p.lineTo(x_start + 5, y - 3.2)
            p.lineTo(x_start + 5, y - 7.8)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
            tx = x_start + loop_w + 5
        else:
            x_start = cx - 4
            c.line(x_start, y + 5.5, x_start - loop_w, y + 5.5)
            c.line(x_start - loop_w, y + 5.5, x_start - loop_w, y - 5.5)
            c.line(x_start - loop_w, y - 5.5, x_start, y - 5.5)
            c.setFillColor(color)
            p = c.beginPath()
            p.moveTo(x_start, y - 5.5)
            p.lineTo(x_start - 5, y - 3.2)
            p.lineTo(x_start - 5, y - 7.8)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
            tx = x_start - loop_w - box_w - 5

        c.setFillColor(LIGHT_BG)
        c.setStrokeColor(colors.HexColor("#CBD5E1"))
        c.setLineWidth(0.75)
        c.roundRect(tx, y - 9.5, box_w, 20, 3, stroke=1, fill=1)

        bx = tx + 9
        by = y + 2
        c.setFillColor(color)
        c.circle(bx, by, 5.8, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 6.0)
        sw = stringWidth(step_label, "Helvetica-Bold", 6.0)
        c.drawString(bx - sw / 2, by - 2.0, step_label)

        c.setFont("Courier-Bold", 6.6)
        c.setFillColor(NAVY)
        c.drawString(tx + 18, y + 2.5, fn_text)
        if detail_text:
            c.setFont("Helvetica", 6.2)
            c.setFillColor(MUTED)
            c.drawString(tx + 18, y - 6.8, detail_text)
        c.restoreState()


# ==============================================================================
# Page 1: GET /health
# ==============================================================================
def page_1_health(c: canvas.Canvas):
    draw_header(
        c, 1, 6, "GET", "/health",
        "Startup Handshake — Verify FastAPI Status, Check .env Keys, and Load Default Models",
        ACTOR_BLUE,
    )
    seq = SequenceDiagram(c, [
        ("User / Browser", "http://localhost:8501", ACTOR_SLATE),
        ("Streamlit Frontend", "frontend/app.py", ACTOR_BLUE),
        ("FastAPI Backend", "backend/main.py", ACTOR_INDIGO),
        ("Config Module", "backend/config.py + .env", ACTOR_EMERALD),
    ])
    seq.draw_backdrop()
    seq.draw_lifelines_and_actors()

    seq.draw_activation(1, 474, 96, ACTOR_BLUE)
    seq.draw_activation(2, 404, 166, ACTOR_INDIGO)
    seq.draw_activation(3, 356, 224, ACTOR_EMERALD)

    seq.draw_msg(468, 0, 1, "1", "Open Streamlit UI -> main()", "Browser loads frontend/app.py on port 8501", color=ACTOR_SLATE)
    seq.draw_self_step(432, 1, "2", "check_backend_health(backend_url)", "Default: http://127.0.0.1:8000 (timeout=5s)")
    seq.draw_msg(394, 1, 2, "3", "requests.get('{url}/health', timeout=5)", "HTTP GET with no request body", color=CALL_BLUE)
    seq.draw_msg(346, 2, 3, "4", "health_check() reads .env config", "GOOGLE_API_KEY, ANTHROPIC_API_KEY, DEFAULT_*_MODEL", color=ACTOR_INDIGO)
    seq.draw_self_step(302, 3, "5", "is_valid_key(key) for both keys", "Checks non-empty & not 'your_...' placeholder", color=GEM_GREEN, side="left")
    seq.draw_msg(246, 3, 2, "6", "return {gemini: True, claude: False} + defaults", "Booleans only — raw API keys NEVER leave backend", is_return=True, color=GEM_GREEN)
    seq.draw_msg(186, 2, 1, "7", "HTTP 200 OK -> HealthResponse JSON", "{status:'ok', providers:{...}, defaults:{...}}", is_return=True, color=RET_PURPLE)
    seq.draw_msg(124, 1, 0, "8", "st.sidebar.success('Backend Connected')", "Pre-fills default model boxes & warns if key is missing", is_return=True, color=ACTOR_BLUE)

    draw_footer(
        c,
        "requests.RequestException -> check_backend_health() returns None -> sidebar shows red 'Backend Offline — start uvicorn backend.main:app --reload'",
        "frontend/app.py:main(), check_backend_health()  |  backend/main.py:health_check()  |  backend/config.py:is_valid_key()",
    )


# ==============================================================================
# Page 2: POST /api/text-to-text
# ==============================================================================
def page_2_text_to_text(c: canvas.Canvas):
    draw_header(
        c, 2, 6, "POST", "/api/text-to-text",
        "Use Case 1 — Multi-Turn Conversational Chatbot (Exact Function Calls & Return Payloads)",
        ACTOR_INDIGO,
    )
    seq = SequenceDiagram(c, [
        ("User / Browser", "Streamlit Chat UI", ACTOR_SLATE),
        ("Streamlit Frontend", "frontend/app.py", ACTOR_BLUE),
        ("FastAPI Route", "backend/main.py", ACTOR_INDIGO),
        ("LLM Service", "gemini / claude_service.py", ACTOR_EMERALD),
        ("External LLM API", "Google / Anthropic SDK", ACTOR_AMBER),
    ])
    seq.draw_backdrop()
    # 1. Draw branch backgrounds FIRST
    seq.draw_branch_bg(364, 266, 2, 4, GEM_BG, ACTOR_EMERALD)
    seq.draw_branch_bg(256, 158, 2, 4, CLD_BG, ACTOR_AMBER)
    # 2. Lifelines & activations
    seq.draw_lifelines_and_actors()
    seq.draw_activation(1, 478, 92, ACTOR_BLUE)
    seq.draw_activation(2, 438, 122, ACTOR_INDIGO)
    seq.draw_activation(3, 344, 166, ACTOR_EMERALD)
    # 3. Branch tags cleanly top-right (never crossed by lifelines!)
    seq.draw_branch_tag(364, 2, "BRANCH A: provider == 'gemini'", ACTOR_EMERALD)
    seq.draw_branch_tag(256, 2, "BRANCH B: provider == 'claude'", ACTOR_AMBER)

    seq.draw_msg(472, 0, 1, "1", "st.chat_input() -> render_text_to_text()", "Appends user turn to st.session_state.chat_messages", color=ACTOR_SLATE)
    seq.draw_msg(432, 1, 2, "2", "post_json('/api/text-to-text')", "Body: {provider, model, messages, max_tokens}", color=CALL_BLUE)
    seq.draw_self_step(392, 2, "3", "api_text_to_text(req: TextToTextRequest)", "Pydantic validates roles & non-empty messages; msg.model_dump()")

    # Gemini
    seq.draw_msg(336, 2, 3, "4A", "gemini_service.text_to_text()", "get_gemini_client() [v1beta]; maps assistant->model", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(308, 3, 4, "5A", "client.models.generate_content()", "contents=types.Content list, temp=0.7", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(280, 4, 2, "6A", "return (model_used, response.text)", "Reply text extracted from GenerateContentResponse", is_return=True, color=GEM_GREEN, bg_halo=GEM_BG)

    # Claude
    seq.draw_msg(228, 2, 3, "4B", "claude_service.text_to_text()", "get_claude_client(); passes user/assistant roles", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(200, 3, 4, "5B", "client.messages.create()", "model, max_tokens, system, messages", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(172, 4, 2, "6B", "return (model_used, _extract_text(res))", "Joins text blocks from response.content list", is_return=True, color=CLD_ORANGE, bg_halo=CLD_BG)

    seq.draw_msg(128, 2, 1, "7", "HTTP 200 -> TextToTextResponse", "JSON: {provider, model, reply}", is_return=True, color=RET_PURPLE)
    seq.draw_msg(96, 1, 0, "8", "st.markdown(reply) + save turn", "Renders assistant bubble & keeps memory", is_return=True, color=ACTOR_BLUE)

    draw_footer(
        c,
        "Bad JSON/empty messages -> HTTP 422  |  Missing API key (ValueError) -> HTTP 400  |  SDK failure -> logger.exception() + HTTP 500 -> st.error()",
        "frontend/app.py:render_text_to_text()  |  backend/main.py:api_text_to_text()  |  services/{gemini,claude}_service.py:text_to_text()",
    )


# ==============================================================================
# Page 3: POST /api/text-to-image
# ==============================================================================
def page_3_text_to_image(c: canvas.Canvas):
    draw_header(
        c, 3, 6, "POST", "/api/text-to-image",
        "Use Case 2 — Text to Image Generation (Gemini Native PNG · Claude Vector SVG)",
        ACTOR_EMERALD,
    )
    seq = SequenceDiagram(c, [
        ("User / Browser", "Streamlit Image UI", ACTOR_SLATE),
        ("Streamlit Frontend", "frontend/app.py", ACTOR_BLUE),
        ("FastAPI Route", "backend/main.py", ACTOR_INDIGO),
        ("Image Service", "gemini / claude_service.py", ACTOR_EMERALD),
        ("External LLM API", "Google / Anthropic SDK", ACTOR_AMBER),
    ])
    seq.draw_backdrop()
    seq.draw_branch_bg(374, 282, 2, 4, GEM_BG, ACTOR_EMERALD)
    seq.draw_branch_bg(272, 180, 2, 4, CLD_BG, ACTOR_AMBER)
    seq.draw_lifelines_and_actors()

    seq.draw_activation(1, 478, 90, ACTOR_BLUE)
    seq.draw_activation(2, 438, 120, ACTOR_INDIGO)
    seq.draw_activation(3, 354, 188, ACTOR_EMERALD)

    seq.draw_branch_tag(374, 2, "BRANCH A: gemini (Native PNG)", ACTOR_EMERALD)
    seq.draw_branch_tag(272, 2, "BRANCH B: claude (Vector SVG)", ACTOR_AMBER)

    seq.draw_msg(472, 0, 1, "1", "Generate Image -> render_text_to_image()", "Captures prompt + aspect_ratio (1:1, 16:9...)", color=ACTOR_SLATE)
    seq.draw_msg(434, 1, 2, "2", "post_json('/api/text-to-image')", "Body: {provider, model, prompt, aspect_ratio}", color=CALL_BLUE)
    seq.draw_self_step(398, 2, "3", "api_text_to_image(req: TextToImageRequest)", "Validates non-empty prompt & aspect_ratio")

    # Gemini
    seq.draw_msg(346, 2, 3, "4A", "gemini_service.text_to_image()", "get_gemini_client() [v1beta]", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(320, 3, 4, "5A", "generate_content(TEXT+IMAGE)", "gemini-3.1-flash-image + ImageConfig", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(294, 4, 2, "6A", "return (model, png_bytes) via _decode_inline_bytes()", "Skips thoughts; raises ValueError(400) w/ finish_reason if empty", is_return=True, color=GEM_GREEN, bg_halo=GEM_BG)

    # Claude
    seq.draw_msg(244, 2, 3, "4B", "claude_service.text_to_image()", "Prompts Claude to draw clean <svg>...</svg>", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(218, 3, 4, "5B", "client.messages.create(SVG)", "max_tokens >= 2048, SVG system prompt", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(192, 4, 2, "6B", "return (model, svg_code) via _extract_svg()", "Extracts <svg>...</svg> block via regex", is_return=True, color=CLD_ORANGE, bg_halo=CLD_BG)

    seq.draw_self_step(156, 2, "7", "base64.b64encode() -> TextToImageResponse", "media_type = 'image/png' or 'image/svg+xml'")
    seq.draw_msg(124, 2, 1, "8", "HTTP 200 -> {media_type, image_base64}", "Unified JSON carrying PNG or SVG bytes", is_return=True, color=RET_PURPLE)
    seq.draw_msg(94, 1, 0, "9", "b64decode() -> st.image / html(svg)", "Displays image + Download PNG/SVG button", is_return=True, color=ACTOR_BLUE)

    draw_footer(
        c,
        "No image / safety filter -> ValueError with finish_reason -> HTTP 400  |  Empty prompt -> HTTP 422  |  SDK error -> HTTP 500",
        "frontend/app.py:render_text_to_image()  |  backend/main.py:api_text_to_image()  |  services/{gemini,claude}_service.py:text_to_image()",
    )


# ==============================================================================
# Page 4: POST /api/image-to-text
# ==============================================================================
def page_4_image_to_text(c: canvas.Canvas):
    draw_header(
        c, 4, 6, "POST", "/api/image-to-text",
        "Use Case 3 — Vision / Image Understanding (Multipart File Upload -> Vision LLM)",
        ACTOR_AMBER,
    )
    seq = SequenceDiagram(c, [
        ("User / Browser", "Streamlit Vision UI", ACTOR_SLATE),
        ("Streamlit Frontend", "frontend/app.py", ACTOR_BLUE),
        ("FastAPI Route", "backend/main.py", ACTOR_INDIGO),
        ("Vision Service", "gemini / claude_service.py", ACTOR_EMERALD),
        ("External LLM API", "Google / Anthropic SDK", ACTOR_AMBER),
    ])
    seq.draw_backdrop()
    seq.draw_branch_bg(364, 266, 2, 4, GEM_BG, ACTOR_EMERALD)
    seq.draw_branch_bg(256, 158, 2, 4, CLD_BG, ACTOR_AMBER)
    seq.draw_lifelines_and_actors()

    seq.draw_activation(1, 478, 92, ACTOR_BLUE)
    seq.draw_activation(2, 438, 122, ACTOR_INDIGO)
    seq.draw_activation(3, 344, 166, ACTOR_EMERALD)

    seq.draw_branch_tag(364, 2, "BRANCH A: gemini (Bytes Part)", ACTOR_EMERALD)
    seq.draw_branch_tag(256, 2, "BRANCH B: claude (Base64 Block)", ACTOR_AMBER)

    seq.draw_msg(472, 0, 1, "1", "Upload image -> render_image_to_text()", "Previews PNG/JPG/WEBP/GIF + question input", color=ACTOR_SLATE)
    seq.draw_msg(432, 1, 2, "2", "post_multipart('/api/image-to-text')", "files={'file':bytes}, data={question,provider}", color=CALL_BLUE)
    seq.draw_self_step(392, 2, "3", "image_bytes = await file.read()", "python-multipart parses UploadFile + Form; checks non-empty")

    # Gemini
    seq.draw_msg(336, 2, 3, "4A", "gemini_service.image_to_text()", "Wraps bytes in types.Part.from_bytes()", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(308, 3, 4, "5A", "generate_content([part, question])", "Native Gemini Vision call", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(280, 4, 2, "6A", "return (model_used, response.text)", "Vision description / Q&A answer", is_return=True, color=GEM_GREEN, bg_halo=GEM_BG)

    # Claude
    seq.draw_msg(228, 2, 3, "4B", "claude_service.image_to_text()", "Normalize jpg->jpeg + base64.b64encode()", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(200, 3, 4, "5B", "messages.create([image, text])", "Anthropic Vision content blocks", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(172, 4, 2, "6B", "return (model_used, _extract_text(res))", "Claude Vision response text", is_return=True, color=CLD_ORANGE, bg_halo=CLD_BG)

    seq.draw_msg(128, 2, 1, "7", "HTTP 200 -> ImageToTextResponse", "JSON: {provider, model, answer}", is_return=True, color=RET_PURPLE)
    seq.draw_msg(96, 1, 0, "8", "st.markdown(result['answer'])", "Displays structured answer under preview", is_return=True, color=ACTOR_BLUE)

    draw_footer(
        c,
        "Empty uploaded file / missing key -> HTTP 400  |  Missing 'file' form part -> HTTP 422  |  Vision API failure -> HTTP 500",
        "frontend/app.py:render_image_to_text()  |  backend/main.py:api_image_to_text()  |  services/{gemini,claude}_service.py:image_to_text()",
    )


# ==============================================================================
# Page 5: POST /api/speech-to-text
# ==============================================================================
def page_5_speech_to_text(c: canvas.Canvas):
    draw_header(
        c, 5, 6, "POST", "/api/speech-to-text",
        "Use Case 4 — Speech to Text & Custom Audio Query (Mic / Upload -> Audio Pipeline)",
        ACTOR_PURPLE,
    )
    seq = SequenceDiagram(c, [
        ("User / Browser", "Mic / Audio Upload", ACTOR_SLATE),
        ("Streamlit Frontend", "frontend/app.py", ACTOR_BLUE),
        ("FastAPI Route", "backend/main.py", ACTOR_INDIGO),
        ("Audio Service", "gemini / claude_service.py", ACTOR_EMERALD),
        ("External API / Lib", "Gemini / SpeechRec+Claude", ACTOR_AMBER),
    ])
    seq.draw_backdrop()
    seq.draw_branch_bg(372, 280, 2, 4, GEM_BG, ACTOR_EMERALD)
    seq.draw_branch_bg(270, 146, 2, 4, CLD_BG, ACTOR_AMBER)
    seq.draw_lifelines_and_actors()

    seq.draw_activation(1, 478, 90, ACTOR_BLUE)
    seq.draw_activation(2, 438, 118, ACTOR_INDIGO)
    seq.draw_activation(3, 352, 154, ACTOR_EMERALD)

    seq.draw_branch_tag(372, 2, "BRANCH A: gemini (1-Step Native Audio)", ACTOR_EMERALD)
    seq.draw_branch_tag(270, 2, "BRANCH B: claude (2-Step: SpeechRec -> Claude)", ACTOR_AMBER)

    seq.draw_msg(472, 0, 1, "1", "Mic/upload + query -> render_speech_to_text()", "Supports preset tasks OR custom audio query", color=ACTOR_SLATE)
    seq.draw_msg(434, 1, 2, "2", "post_multipart('/api/speech-to-text')", "files={'file':audio}, data={prompt,transcript_only}", color=CALL_BLUE)
    seq.draw_self_step(396, 2, "3", "await file.read() + _guess_audio_mime()", "Detects audio/wav, mp3, mp4, ogg, flac")

    # Gemini
    seq.draw_msg(344, 2, 3, "4A", "gemini_service.speech_to_text()", "Wraps bytes in types.Part.from_bytes()", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(318, 3, 4, "5A", "generate_content([audio, prompt])", "Gemini listens & answers directly in 1 call", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(292, 4, 2, "6A", "return (model_used, answer) [transcript=None]", "Direct multimodal speech output", is_return=True, color=GEM_GREEN, bg_halo=GEM_BG)

    # Claude (generous vertical spacing for 4 steps!)
    seq.draw_msg(242, 2, 3, "4B", "claude_service.speech_to_text()", "Loads WAV into io.BytesIO for sr.AudioFile()", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(214, 3, 4, "5B", "sr.Recognizer().recognize_google()", "Step 1: WAV -> transcript (stops if tx_only)", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(186, 3, 4, "6B", "client.messages.create(tx+prompt)", "Step 2: Claude runs summary / custom query", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(158, 4, 2, "7B", "return (model_used, transcript, answer)", "Returns BOTH raw transcript and Claude's answer", is_return=True, color=CLD_ORANGE, bg_halo=CLD_BG)

    seq.draw_msg(122, 2, 1, "8", "HTTP 200 -> SpeechToTextResponse", "JSON: {provider, model, transcript, answer}", is_return=True, color=RET_PURPLE)
    seq.draw_msg(92, 1, 0, "9", "Show transcript + st.markdown(answer)", "Displays spoken text + answer to query", is_return=True, color=ACTOR_BLUE)

    draw_footer(
        c,
        "Unclear speech (sr.UnknownValueError) / empty file -> HTTP 400  |  Missing file -> HTTP 422  |  Audio/SDK error -> HTTP 500",
        "frontend/app.py:render_speech_to_text()  |  backend/main.py:api_speech_to_text()  |  services/{gemini,claude}_service.py:speech_to_text()",
    )


# ==============================================================================
# Page 6: POST /api/text-to-speech
# ==============================================================================
def page_6_text_to_speech(c: canvas.Canvas):
    draw_header(
        c, 6, 6, "POST", "/api/text-to-speech",
        "Use Case 5 — Text to Speech & Optional Voice Chatbot Reply (WAV / MP3 Audio)",
        ACTOR_CYAN,
    )
    seq = SequenceDiagram(c, [
        ("User / Browser", "Streamlit TTS UI", ACTOR_SLATE),
        ("Streamlit Frontend", "frontend/app.py", ACTOR_BLUE),
        ("FastAPI Route", "backend/main.py", ACTOR_INDIGO),
        ("TTS Service", "gemini / claude_service.py", ACTOR_EMERALD),
        ("External API / Lib", "Gemini TTS / Claude+gTTS", ACTOR_AMBER),
    ])
    seq.draw_backdrop()
    seq.draw_branch_bg(374, 282, 2, 4, GEM_BG, ACTOR_EMERALD)
    seq.draw_branch_bg(272, 180, 2, 4, CLD_BG, ACTOR_AMBER)
    seq.draw_lifelines_and_actors()

    seq.draw_activation(1, 478, 90, ACTOR_BLUE)
    seq.draw_activation(2, 438, 120, ACTOR_INDIGO)
    seq.draw_activation(3, 354, 188, ACTOR_EMERALD)

    seq.draw_branch_tag(374, 2, "BRANCH A: gemini (v1beta TTS -> WAV)", ACTOR_EMERALD)
    seq.draw_branch_tag(272, 2, "BRANCH B: claude (Claude -> gTTS MP3)", ACTOR_AMBER)

    seq.draw_msg(472, 0, 1, "1", "Generate Speech -> render_text_to_speech()", "Text + ask_llm_first + voice_name / language", color=ACTOR_SLATE)
    seq.draw_msg(434, 1, 2, "2", "post_json('/api/text-to-speech')", "Body: {provider, text, ask_llm_first, voice/lang}", color=CALL_BLUE)
    seq.draw_self_step(398, 2, "3", "api_text_to_speech(req: TextToSpeechRequest)", "Pydantic validates text length & provider")

    # Gemini
    seq.draw_msg(346, 2, 3, "4A", "gemini_service.text_to_speech()", "Optional text_model call if ask_llm_first=True", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(320, 3, 4, "5A", "generate_content(AUDIO+SpeechCfg)", "v1beta PrebuiltVoiceConfig on gemini-3.8-flash-tts", color=GEM_GREEN, bg_halo=GEM_BG)
    seq.draw_msg(294, 4, 2, "6A", "return (text_spoken, _ensure_wav_bytes(pcm))", "Wraps 24kHz 16-bit PCM into WAV via wave module", is_return=True, color=GEM_GREEN, bg_halo=GEM_BG)

    # Claude + gTTS
    seq.draw_msg(244, 2, 3, "4B", "claude_service.text_to_speech()", "Optional Claude reply if ask_llm_first=True", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(218, 3, 4, "5B", "gTTS(text_spoken, lang).write_to_fp()", "Synthesizes MP3 bytes directly in io.BytesIO", color=CLD_ORANGE, bg_halo=CLD_BG)
    seq.draw_msg(192, 4, 2, "6B", "return (text_spoken, mp3_bytes)", "Returns spoken text + raw MP3 bytes", is_return=True, color=CLD_ORANGE, bg_halo=CLD_BG)

    seq.draw_self_step(156, 2, "7", "base64.b64encode() -> TextToSpeechResponse", "media_type = 'audio/wav' (Gemini) or 'audio/mpeg' (Claude)")
    seq.draw_msg(124, 2, 1, "8", "HTTP 200 -> {text_spoken, audio_base64}", "Carries BOTH chatbot reply & audio together", is_return=True, color=RET_PURPLE)
    seq.draw_msg(94, 1, 0, "9", "b64decode() -> st.audio() + Download", "Plays audio inline + shows text_spoken if chatbot", is_return=True, color=ACTOR_BLUE)

    draw_footer(
        c,
        "Missing key -> HTTP 400  |  Empty text -> HTTP 422  |  TTS/gTTS failure -> logger.exception() + HTTP 500 -> st.error()",
        "frontend/app.py:render_text_to_speech()  |  backend/main.py:api_text_to_speech()  |  services/{gemini,claude}_service.py:text_to_speech()",
    )


def generate_pdf(output_path: Path):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(output_path), pagesize=landscape(A4))
    c.setTitle("GenAI Multimodal Chatbot - Function Call & Response Sequences")
    c.setAuthor("GenAI Bootcamp")

    pages = [
        page_1_health,
        page_2_text_to_text,
        page_3_text_to_image,
        page_4_image_to_text,
        page_5_speech_to_text,
        page_6_text_to_speech,
    ]
    for idx, fn in enumerate(pages):
        fn(c)
        if idx < len(pages) - 1:
            c.showPage()

    c.save()
    print(f"Generated {len(pages)}-page Sequence Diagram PDF: {output_path}")


if __name__ == "__main__":
    out = Path(__file__).resolve().parent / "api_function_call_sequences.pdf"
    generate_pdf(out)
