"""Generate the presentation-ready AgentCart technical handbook PDF."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.platypus import (
    Flowable,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = ROOT / "output" / "pdf" / "agentcart-technical-handbook.pdf"

NAVY = colors.HexColor("#081326")
INK = colors.HexColor("#10213F")
BLUE = colors.HexColor("#2F6FED")
BLUE_DARK = colors.HexColor("#1748B7")
BLUE_SOFT = colors.HexColor("#EAF1FF")
MINT = colors.HexColor("#48CFA5")
MINT_SOFT = colors.HexColor("#E6F8F2")
AMBER = colors.HexColor("#E8A63B")
AMBER_SOFT = colors.HexColor("#FFF4DF")
RED = colors.HexColor("#D84A4A")
RED_SOFT = colors.HexColor("#FDECEC")
SLATE = colors.HexColor("#52627A")
MUTED = colors.HexColor("#718096")
LINE = colors.HexColor("#D8E0EC")
PANEL = colors.HexColor("#F5F8FC")
WHITE = colors.white


class LifecycleDiagram(Flowable):
    def __init__(self, labels: list[str], width: float = 176 * mm, height: float = 27 * mm):
        super().__init__()
        self.labels = labels
        self.width = width
        self.height = height

    def draw(self) -> None:
        canvas = self.canv
        box_w = 25 * mm
        box_h = 12 * mm
        gap = (self.width - box_w * len(self.labels)) / (len(self.labels) - 1)
        y = 7 * mm
        for index, label in enumerate(self.labels):
            x = index * (box_w + gap)
            canvas.setFillColor(BLUE if index in {0, 3} else INK)
            canvas.roundRect(x, y, box_w, box_h, 3 * mm, fill=1, stroke=0)
            canvas.setFillColor(WHITE)
            canvas.setFont("Helvetica-Bold", 7.2)
            canvas.drawCentredString(x + box_w / 2, y + 4.2 * mm, label)
            if index < len(self.labels) - 1:
                start = x + box_w
                end = x + box_w + gap
                canvas.setStrokeColor(MINT)
                canvas.setLineWidth(1.4)
                canvas.line(start + 1 * mm, y + box_h / 2, end - 2 * mm, y + box_h / 2)
                canvas.setFillColor(MINT)
                canvas.drawPath(self._arrow(end - 2 * mm, y + box_h / 2), fill=1, stroke=0)

    def _arrow(self, x: float, y: float):
        path = self.canv.beginPath()
        path.moveTo(x, y)
        path.lineTo(x - 2.4 * mm, y + 1.8 * mm)
        path.lineTo(x - 2.4 * mm, y - 1.8 * mm)
        path.close()
        return path


class ArchitectureDiagram(Flowable):
    def __init__(self, width: float = 176 * mm, height: float = 95 * mm):
        super().__init__()
        self.width = width
        self.height = height

    def _box(self, x: float, y: float, w: float, h: float, title: str, subtitle: str, fill, stroke=LINE):
        c = self.canv
        c.setFillColor(fill)
        c.setStrokeColor(stroke)
        c.setLineWidth(0.7)
        c.roundRect(x, y, w, h, 3 * mm, fill=1, stroke=1)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 8.5)
        c.drawCentredString(x + w / 2, y + h - 6 * mm, title)
        c.setFillColor(SLATE)
        c.setFont("Helvetica", 6.5)
        c.drawCentredString(x + w / 2, y + 4.5 * mm, subtitle)

    def _line(self, x1: float, y1: float, x2: float, y2: float, label: str = ""):
        c = self.canv
        c.setStrokeColor(colors.HexColor("#80A4E8"))
        c.setLineWidth(1.1)
        c.line(x1, y1, x2, y2)
        if label:
            c.setFillColor(MUTED)
            c.setFont("Helvetica", 5.8)
            c.drawCentredString((x1 + x2) / 2, (y1 + y2) / 2 + 2 * mm, label)

    def draw(self) -> None:
        c = self.canv
        w = 37 * mm
        h = 18 * mm
        xs = [0, 46 * mm, 92 * mm, 138 * mm]
        top = 67 * mm
        bottom = 26 * mm

        self._box(xs[0], top, w, h, "Buyer Agent", "request + ceiling", BLUE_SOFT, BLUE)
        self._box(xs[1], top, w, h, "Intent + Catalog", "typed hard filters", PANEL)
        self._box(xs[2], top, w, h, "Growth Agent", "contextual proposal", MINT_SOFT, MINT)
        self._box(xs[3], top, w, h, "Policy Engine", "12 deterministic rules", AMBER_SOFT, AMBER)
        self._box(xs[3], bottom, w, h, "Transaction", "provider boundary", BLUE_SOFT, BLUE)
        self._box(xs[2], bottom, w, h, "Razorpay", "test Order + HMAC", PANEL)
        self._box(xs[1], bottom, w, h, "PostgreSQL", "durable source of truth", MINT_SOFT, MINT)
        self._box(xs[0], bottom, w, h, "Evidence", "SSE + PDF/CSV/JSON", PANEL)

        mid_top = top + h / 2
        mid_bottom = bottom + h / 2
        self._line(xs[0] + w, mid_top, xs[1], mid_top)
        self._line(xs[1] + w, mid_top, xs[2], mid_top)
        self._line(xs[2] + w, mid_top, xs[3], mid_top)
        self._line(xs[3] + w / 2, top, xs[3] + w / 2, bottom + h, "approved")
        self._line(xs[3], mid_bottom, xs[2] + w, mid_bottom)
        self._line(xs[2], mid_bottom, xs[1] + w, mid_bottom)
        self._line(xs[1], mid_bottom, xs[0] + w, mid_bottom)

        c.setFillColor(RED_SOFT)
        c.setStrokeColor(RED)
        c.roundRect(113 * mm, 1 * mm, 62 * mm, 14 * mm, 3 * mm, fill=1, stroke=1)
        c.setFillColor(RED)
        c.setFont("Helvetica-Bold", 7)
        c.drawCentredString(144 * mm, 9 * mm, "RECOVERABLE FAILURE")
        c.setFillColor(SLATE)
        c.setFont("Helvetica", 6)
        c.drawCentredString(144 * mm, 5 * mm, "one retry, then policy revalidation")
        self._line(144 * mm, 15 * mm, 156 * mm, bottom, "")


class TopologyDiagram(Flowable):
    def __init__(self, width: float = 176 * mm, height: float = 79 * mm):
        super().__init__()
        self.width = width
        self.height = height

    def draw(self) -> None:
        c = self.canv
        boxes = [
            (0, 48, 35, 18, "Browser", "merchant UI", BLUE_SOFT, BLUE),
            (47, 48, 38, 18, "Next.js", "Vercel web", PANEL, LINE),
            (97, 48, 38, 18, "FastAPI", "Vercel Python", BLUE_SOFT, BLUE),
            (141, 48, 35, 18, "Razorpay", "test mode", AMBER_SOFT, AMBER),
            (97, 7, 38, 18, "Neon", "PostgreSQL", MINT_SOFT, MINT),
            (141, 7, 35, 18, "Exports", "PDF/CSV/JSON", PANEL, LINE),
        ]
        for x_mm, y_mm, w_mm, h_mm, title, sub, fill, stroke in boxes:
            x, y, w, h = x_mm * mm, y_mm * mm, w_mm * mm, h_mm * mm
            c.setFillColor(fill)
            c.setStrokeColor(stroke)
            c.roundRect(x, y, w, h, 3 * mm, fill=1, stroke=1)
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 8)
            c.drawCentredString(x + w / 2, y + 10 * mm, title)
            c.setFillColor(SLATE)
            c.setFont("Helvetica", 6.2)
            c.drawCentredString(x + w / 2, y + 5 * mm, sub)

        c.setStrokeColor(colors.HexColor("#80A4E8"))
        c.setLineWidth(1.2)
        for x1, y1, x2, y2 in [
            (35, 57, 47, 57),
            (85, 57, 97, 57),
            (135, 57, 141, 57),
            (116, 48, 116, 25),
            (135, 16, 141, 16),
        ]:
            c.line(x1 * mm, y1 * mm, x2 * mm, y2 * mm)
        c.setFillColor(MUTED)
        c.setFont("Helvetica", 6)
        c.drawString(49 * mm, 61 * mm, "HTTPS")
        c.drawString(87 * mm, 61 * mm, "REST + SSE")
        c.drawString(102 * mm, 34 * mm, "TLS pooled SQL")
        c.drawString(137 * mm, 61 * mm, "SDK")
        c.drawString(143 * mm, 20 * mm, "server generated")


def styles():
    base = getSampleStyleSheet()
    return {
        "cover_eyebrow": ParagraphStyle(
            "CoverEyebrow", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=9,
            leading=12, textColor=colors.HexColor("#8FB1F4"), tracking=2.0, spaceAfter=8,
        ),
        "cover_title": ParagraphStyle(
            "CoverTitle", parent=base["Title"], fontName="Helvetica-Bold", fontSize=34,
            leading=38, textColor=WHITE, alignment=TA_LEFT, spaceAfter=9,
        ),
        "cover_sub": ParagraphStyle(
            "CoverSub", parent=base["BodyText"], fontName="Helvetica", fontSize=13,
            leading=19, textColor=colors.HexColor("#D9E5FA"), spaceAfter=18,
        ),
        "cover_meta": ParagraphStyle(
            "CoverMeta", parent=base["BodyText"], fontName="Helvetica", fontSize=7.2,
            leading=10.2, textColor=colors.HexColor("#A8BCDD"),
        ),
        "chapter": ParagraphStyle(
            "Chapter", parent=base["Heading1"], fontName="Helvetica-Bold", fontSize=22,
            leading=27, textColor=INK, spaceBefore=0, spaceAfter=8,
        ),
        "kicker": ParagraphStyle(
            "Kicker", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=7.5,
            leading=10, textColor=BLUE, tracking=1.6, spaceAfter=5,
        ),
        "h2": ParagraphStyle(
            "H2", parent=base["Heading2"], fontName="Helvetica-Bold", fontSize=12.5,
            leading=16, textColor=INK, spaceBefore=11, spaceAfter=5,
        ),
        "h3": ParagraphStyle(
            "H3", parent=base["Heading3"], fontName="Helvetica-Bold", fontSize=9.5,
            leading=12, textColor=INK, spaceBefore=8, spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "Body", parent=base["BodyText"], fontName="Helvetica", fontSize=8.6,
            leading=13, textColor=SLATE, spaceAfter=6,
        ),
        "small": ParagraphStyle(
            "Small", parent=base["BodyText"], fontName="Helvetica", fontSize=7.2,
            leading=10.2, textColor=SLATE,
        ),
        "tiny": ParagraphStyle(
            "Tiny", parent=base["BodyText"], fontName="Helvetica", fontSize=6.2,
            leading=8.3, textColor=SLATE,
        ),
        "table_head": ParagraphStyle(
            "TableHead", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=6.7,
            leading=8.2, textColor=WHITE,
        ),
        "table_cell": ParagraphStyle(
            "TableCell", parent=base["Normal"], fontName="Helvetica", fontSize=6.7,
            leading=9, textColor=SLATE,
        ),
        "table_cell_bold": ParagraphStyle(
            "TableCellBold", parent=base["Normal"], fontName="Helvetica-Bold", fontSize=6.7,
            leading=9, textColor=INK,
        ),
        "code": ParagraphStyle(
            "Code", parent=base["Code"], fontName="Courier", fontSize=6.9,
            leading=9.5, textColor=INK, backColor=PANEL, borderColor=LINE, borderWidth=.5,
            borderPadding=7, spaceBefore=4, spaceAfter=7,
        ),
        "quote": ParagraphStyle(
            "Quote", parent=base["BodyText"], fontName="Helvetica-Bold", fontSize=11,
            leading=16, textColor=BLUE_DARK, leftIndent=8 * mm, rightIndent=8 * mm,
            spaceBefore=8, spaceAfter=10, alignment=TA_CENTER,
        ),
    }


S = styles()


def para(text: str, style: str = "body") -> Paragraph:
    return Paragraph(text, S[style])


def title_block(number: str, title: str, intro: str = "") -> list:
    content = [para(f"SECTION {number}", "kicker"), para(title, "chapter")]
    if intro:
        content.append(para(intro))
    content.append(Spacer(1, 2 * mm))
    return content


def bullet(text: str, color=BLUE) -> Table:
    marker = Table([[""]], colWidths=[2 * mm], rowHeights=[2 * mm])
    marker.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), color), ("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
    table = Table([[marker, para(text, "body")]], colWidths=[5 * mm, 168 * mm])
    table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 2), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    return table


def callout(title: str, text: str, accent=BLUE, fill=BLUE_SOFT) -> Table:
    block = Table(
        [[para(title, "table_cell_bold")], [para(text, "small")]],
        colWidths=[168 * mm],
    )
    block.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), fill),
        ("BOX", (0, 0), (-1, -1), .7, accent),
        ("LINEBEFORE", (0, 0), (0, -1), 3, accent),
        ("LEFTPADDING", (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, 0), 8),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 8),
        ("TOPPADDING", (0, 1), (-1, 1), 2),
    ]))
    return block


def data_table(headers: list[str], rows: list[list[str]], widths: list[float], compact: bool = False) -> Table:
    cell_style = "tiny" if compact else "table_cell"
    values = [[para(value, "table_head") for value in headers]]
    for row in rows:
        values.append([para(str(value), "table_cell_bold" if index == 0 else cell_style) for index, value in enumerate(row)])
    table = Table(values, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("TEXTCOLOR", (0, 0), (-1, 0), WHITE),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, PANEL]),
        ("GRID", (0, 0), (-1, -1), .35, LINE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def page_break() -> PageBreak:
    return PageBreak()


def draw_cover(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#102B59"))
    canvas.circle(176 * mm, 257 * mm, 64 * mm, fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#173B75"))
    canvas.circle(189 * mm, 270 * mm, 37 * mm, fill=1, stroke=0)
    canvas.setFillColor(BLUE)
    canvas.roundRect(20 * mm, 250 * mm, 31 * mm, 31 * mm, 8 * mm, fill=1, stroke=0)
    canvas.setStrokeColor(WHITE)
    canvas.setLineWidth(2.7)
    canvas.line(27 * mm, 264 * mm, 43 * mm, 264 * mm)
    canvas.line(30 * mm, 264 * mm, 34 * mm, 254 * mm)
    canvas.line(34 * mm, 254 * mm, 43 * mm, 254 * mm)
    canvas.circle(35 * mm, 250 * mm, 1.6 * mm, fill=0, stroke=1)
    canvas.circle(42 * mm, 250 * mm, 1.6 * mm, fill=0, stroke=1)
    canvas.setStrokeColor(MINT)
    canvas.line(37 * mm, 269 * mm, 37 * mm, 275 * mm)
    canvas.line(37 * mm, 275 * mm, 34 * mm, 272 * mm)
    canvas.line(37 * mm, 275 * mm, 40 * mm, 272 * mm)
    canvas.setFillColor(colors.HexColor("#8FB1F4"))
    canvas.setFont("Helvetica", 7)
    canvas.drawString(20 * mm, 15 * mm, "RAZORPAY TRACK 01 / AI GROWTH AND AGENTIC COMMERCE")
    canvas.setFillColor(colors.HexColor("#7187A8"))
    canvas.drawRightString(190 * mm, 15 * mm, "AGENTCART / 2026")
    canvas.restoreState()


def draw_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(WHITE)
    canvas.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
    canvas.setFillColor(BLUE)
    canvas.rect(17 * mm, 282 * mm, 10 * mm, 2 * mm, fill=1, stroke=0)
    canvas.setFillColor(INK)
    canvas.setFont("Helvetica-Bold", 7.5)
    canvas.drawString(30 * mm, 281.6 * mm, "AGENTCART TECHNICAL HANDBOOK")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(.45)
    canvas.line(17 * mm, 16 * mm, 193 * mm, 16 * mm)
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 6.5)
    canvas.drawString(17 * mm, 11 * mm, "Policy-gated AI commerce for Razorpay merchants")
    canvas.drawRightString(193 * mm, 11 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build_story() -> list:
    generated = datetime.now(UTC).strftime("%d %B %Y")
    story: list = [
        Spacer(1, 67 * mm),
        para("TECHNICAL HANDBOOK", "cover_eyebrow"),
        para("AgentCart", "cover_title"),
        para("Policy-gated AI commerce for Razorpay merchants", "cover_sub"),
        callout(
            "THE CORE IDEA",
            "Make a merchant transactable by autonomous buyers while keeping every money action bounded, explainable, recoverable, and exportable.",
            accent=MINT,
            fill=MINT_SOFT,
        ),
        Spacer(1, 12 * mm),
        data_table(
            ["STATUS", "TRACK", "PRODUCTION", "VERSION"],
            [["Submission ready", "Razorpay Track 01", "Vercel + Neon", "1.2"]],
            [40 * mm, 45 * mm, 45 * mm, 38 * mm],
        ),
        Spacer(1, 10 * mm),
        para(f"Prepared {generated} · Repository: github.com/kh-bikash/agentcart", "cover_meta"),
        page_break(),
    ]

    story += title_block("01", "Executive summary", "What AgentCart is, the commercial result it proves, and the design principle that makes it safe.")
    story += [
        para("AgentCart is a policy-gated commerce gateway that converts a natural-language purchase request into a typed authorization, selects an eligible product, proposes a relevant cross-sell, validates buyer and merchant controls, executes through a registered payment provider, handles one permitted failure, and records the complete decision chain."),
        para("AgentCart does not give an AI agent a payment secret. Agents propose structured decisions; deterministic code owns authorization, payment execution, retry limits, persistence, verification, and revenue attribution.", "quote"),
        data_table(
            ["BUYER LIMIT", "BASE PRODUCT", "CROSS-SELL", "FINAL ORDER", "ATTRIBUTED"],
            [["INR 6,500", "INR 5,499", "INR 599", "INR 6,098", "+ INR 599"]],
            [32 * mm, 34 * mm, 34 * mm, 34 * mm, 34 * mm],
        ),
        para("Track 01 fit", "h2"),
        bullet("Agent-readable commerce: versioned manifest and structured catalog, search, quote, policy, checkout, order, and audit APIs."),
        bullet("Revenue growth: a contextual cross-sell is attached only when buyer authorization and merchant policy both allow it."),
        bullet("Explainable execution: every state transition becomes a durable audit event with actor, reason, status, time, and metadata."),
        bullet("Graceful failure: one UPI failure can switch only to an already-authorized Card route after every policy is reevaluated."),
        bullet("Razorpay-ready boundary: real test Order creation, Checkout signature verification, and raw-body webhook HMAC validation."),
        Spacer(1, 3 * mm),
        callout("DEFENDABLE CLAIM", "The genuine provider action is Razorpay test Order creation. The canonical UPI failure and Card recovery are deterministic payment-outcome simulation and are explicitly labeled as such until Checkout or webhook confirmation is supplied.", AMBER, AMBER_SOFT),
        page_break(),
    ]

    story += title_block("02", "System goals and boundaries", "The project is intentionally narrow around the high-risk commerce path.")
    story += [
        data_table(
            ["GOAL", "IMPLEMENTATION", "EVIDENCE"],
            [
                ["Agent-buyable merchant", "Typed catalog and commerce surface", "68 products and versioned manifest"],
                ["Safe autonomy", "Independent deterministic policy gates", "12 explicit checks recorded"],
                ["Revenue growth", "Contextual product complement", "Exact INR 599 attribution"],
                ["Payment resilience", "Classified alternate-route recovery", "Exactly one policy-revalidated retry"],
                ["Operational proof", "Durable ordered event model", "15-event trace and resumable SSE"],
                ["Portable evidence", "Server-side format generators", "PDF, CSV, JSON and SHA-256 hash"],
            ],
            [44 * mm, 65 * mm, 59 * mm],
        ),
        para("Non-goals", "h2"),
        bullet("AgentCart does not claim ACP, AP2, or x402 compliance. Those are future adapter seams that require verified mappings and conformance tests."),
        bullet("The canonical demo is not a live capture flow. It creates a real test Order but uses an explicit deterministic instrument-outcome story for repeatable judging."),
        bullet("The demo does not infer causal lift. Incremental revenue equals final order value minus base order value for a demonstrated attached item."),
        bullet("The submission does not expose arbitrary network access, raw payment credentials, or hidden model reasoning to any agent role."),
        para("Trust model", "h2"),
        LifecycleDiagram(["PROPOSE", "VALIDATE", "AUTHORIZE", "EXECUTE", "VERIFY", "AUDIT"]),
        para("Each stage has a distinct owner. Proposals are untrusted until validated; authorization is explicit; execution is restricted to a provider adapter; verification binds results to server state; audit is durable and exportable."),
        page_break(),
    ]

    story += title_block("03", "Architecture", "A control-plane architecture separates agent reasoning from financial authority.")
    story += [
        ArchitectureDiagram(),
        para("Control flow", "h2"),
        data_table(
            ["LAYER", "OWNS", "MUST NOT OWN"],
            [
                ["Agent proposal", "Intent, ranking, contextual suggestion", "Credentials, policy bypass, retry count"],
                ["Policy control", "Spend, category, merchant, instrument, inventory, upsell limits", "Provider side effects"],
                ["Transaction", "Order creation and allowed state changes", "Arbitrary network destinations"],
                ["Provider adapter", "Razorpay SDK and simulated demo boundary", "Buyer authorization expansion"],
                ["Repository", "Durability and exact reconstruction", "Business policy decisions"],
                ["Evidence", "Ordered replay, exports, integrity hash", "Mutation of the source record"],
            ],
            [36 * mm, 67 * mm, 65 * mm],
        ),
        callout("KEY INVARIANT", "A model may propose a product or cross-sell. Only deterministic services can turn a proposal into an authorized financial action.", BLUE, BLUE_SOFT),
        page_break(),
    ]

    story += title_block("04", "Canonical transaction walkthrough", "The 45-second demo is a compact proof of discovery, growth, safety, recovery, and evidence.")
    timeline_rows = [
        ["+0s", "Buyer Agent", "Request received", "Keyboard request with a hard INR 6,500 ceiling"],
        ["+3s", "Intent Agent", "Intent parsed", "Typed requirements and bounded authorization"],
        ["+6s", "Catalog Agent", "Catalog search", "68 evaluated; hard constraints applied"],
        ["+9s", "Catalog Agent", "Product selected", "KeyPro 75 at INR 5,499"],
        ["+12s", "Growth Agent", "Opportunity proposed", "Wrist rest adds INR 599 within authorization"],
        ["+15s", "Policy Engine", "Buyer approved", "Spend, category, merchant, cross-sell, UPI"],
        ["+18s", "Policy Engine", "Merchant approved", "Inventory, eligibility, order, upsell"],
        ["+21s", "Transaction", "Order created", "Razorpay test Order for INR 6,098"],
        ["+25s", "Transaction", "Payment failed", "UPI authorization expired; recoverable"],
        ["+28s", "Recovery", "Recovery started", "One alternate route permitted"],
        ["+31s", "Policy Engine", "Recovery approved", "Full buyer and merchant rules rerun for Card"],
        ["+34s", "Recovery", "Card attempted", "Attempt 2; no further retry path"],
        ["+38s", "Transaction", "Payment successful", "Scripted outcome confirms INR 6,098"],
        ["+41s", "Transaction", "Order confirmed", "Order and inventory finalization recorded"],
        ["+45s", "Measurement", "Revenue attributed", "Exactly INR 599 from contextual cross-sell"],
    ]
    story += [
        data_table(["TIME", "ACTOR", "EVENT", "EXPLANATION"], timeline_rows, [18 * mm, 34 * mm, 42 * mm, 74 * mm], compact=True),
        Spacer(1, 4 * mm),
        callout("WHY THE FAILURE MATTERS", "A happy path shows that an API can place an order. The failure path proves that autonomy remains bounded under changing conditions.", RED, RED_SOFT),
        page_break(),
    ]

    story += title_block("05", "Agent roles and deterministic services", "AgentCart uses named roles for explainability while keeping authority in code.")
    story += [
        data_table(
            ["ROLE", "INPUT", "OUTPUT", "CONTROL"],
            [
                ["Buyer Intent Agent", "Free-text request", "StructuredIntent + Authorization", "Spend ceiling cannot be silently increased"],
                ["Catalog Agent", "Typed requirements", "Ranked eligible products", "Hard filters run before ranking"],
                ["Merchant Growth Agent", "Selected product + intent", "GrowthDecision", "Proposal must fit complement, spend, and cross-sell limits"],
                ["Policy Engine", "Authorization, policy, products, method", "Per-rule PolicyDecision", "Every check must pass"],
                ["Transaction Agent", "Approved quote", "Provider Order and attempts", "Registered provider only"],
                ["Recovery Agent", "Failure classification", "One alternate method", "Method pre-authorized; all rules rerun"],
                ["Measurement Agent", "Final and base order", "RevenueAttribution", "Arithmetic attribution only"],
            ],
            [36 * mm, 39 * mm, 42 * mm, 51 * mm],
            compact=True,
        ),
        para("Typed contracts", "h2"),
        para("Pydantic schemas define intent, authorization, product, policy decision, payment result, audit event, and demo result shapes. This converts loosely expressed goals into objects that deterministic services can validate. The model boundary is therefore data, not authority."),
        para("Provider abstraction", "h2"),
        para("`PaymentProvider` defines `create_order` and `pay`. `RazorpayPaymentProvider` creates a genuine test Order using server credentials. `DemoPaymentProvider` creates deterministic, visibly simulated attempts. The orchestrator never receives an arbitrary provider URL."),
        callout("RECOVERY INVARIANT", "The automatic retry budget is one. The alternate payment method must already be authorized. A second recovery branch does not exist.", AMBER, AMBER_SOFT),
        page_break(),
    ]

    story += title_block("06", "Policy engine", "Buyer permissions and merchant autonomy settings are independent and must both approve.")
    buyer_rules = [
        ["MAX_SPEND", "Total <= authorized maximum", "Overspending"],
        ["APPROVAL_THRESHOLD", "Total <= autonomous threshold", "Missing human approval"],
        ["CROSS_SELL_PERMISSION", "Additions explicitly enabled", "Unauthorized cart mutation"],
        ["CROSS_SELL_LIMIT", "Additional value <= limit", "Excessive attachment"],
        ["CATEGORY_ALLOWED", "All categories approved", "Out-of-scope buying"],
        ["MERCHANT_TRUST", "Merchant allow-listed", "Untrusted counterparty"],
        ["PAYMENT_METHOD", "Instrument in allowed methods", "Unauthorized route switching"],
    ]
    merchant_rules = [
        ["INVENTORY_AVAILABLE", "Inventory >= minimum", "Unsafe fulfillment"],
        ["AUTO_UPSELL", "Automatic additions enabled", "Merchant policy violation"],
        ["UPSELL_PERCENTAGE", "Extra/base <= percentage", "Aggressive growth"],
        ["MAXIMUM_ORDER", "Total <= merchant maximum", "Excess autonomous exposure"],
        ["PRODUCT_ELIGIBILITY", "Categories eligible", "Restricted product sale"],
    ]
    story += [
        para("Buyer-owned controls", "h2"),
        data_table(["RULE", "PASS CONDITION", "RISK BLOCKED"], buyer_rules, [48 * mm, 65 * mm, 55 * mm]),
        para("Merchant-owned controls", "h2"),
        data_table(["RULE", "PASS CONDITION", "RISK BLOCKED"], merchant_rules, [48 * mm, 65 * mm, 55 * mm]),
        Spacer(1, 3 * mm),
        callout("REVALIDATION", "Changing the payment method changes the action being authorized. AgentCart reruns both policy sets before Card attempt 2 instead of reusing the UPI approval.", BLUE, BLUE_SOFT),
        page_break(),
    ]

    story += title_block("07", "Razorpay payment boundary", "Provider credentials stay server-side and verification is bound to persisted server state.")
    story += [
        para("Order creation", "h2"),
        bullet("The FastAPI service selects `RazorpayPaymentProvider` only when both test Key ID and Key Secret are configured."),
        bullet("Order amounts are converted from INR units to Razorpay currency subunits before SDK submission."),
        bullet("The session ID becomes the receipt reference and the returned provider Order ID is persisted."),
        para("Checkout signature verification", "h2"),
        data_table(
            ["STEP", "SERVER ACTION", "FAILURE RESPONSE"],
            [
                ["1", "Load the session and expected provider Order ID", "404 if the session is missing"],
                ["2", "Compare client order with the persisted order", "409 on mismatch"],
                ["3", "Compute HMAC-SHA256 over order_id|payment_id", "401 on invalid signature"],
                ["4", "Compare in constant time", "Verified result only on exact match"],
            ],
            [18 * mm, 100 * mm, 50 * mm],
        ),
        para("Webhook verification", "h2"),
        bullet("Read the exact raw request body before parsing JSON."),
        bullet("Compute HMAC-SHA256 with the separate webhook secret."),
        bullet("Compare against `X-Razorpay-Signature` with `hmac.compare_digest`."),
        bullet("Return 409 if the webhook secret is absent and 401 if the signature is invalid."),
        bullet("Recommended events: payment.captured, payment.failed, and order.paid."),
        callout("SECRET SEPARATION", "The Razorpay API Key Secret and webhook secret serve different trust boundaries and must not be reused. Neither belongs in the browser bundle or repository.", RED, RED_SOFT),
        page_break(),
    ]

    story += title_block("08", "Persistence and data model", "PostgreSQL is the source of truth; in-process state is only a read optimization.")
    story += [
        data_table(
            ["ENTITY", "PURPOSE", "KEY RELATION"],
            [
                ["Merchant", "Merchant identity and provider mode", "Owns products, policies, sessions"],
                ["Product + Inventory", "Agent-readable offer and stock", "Product has one inventory record"],
                ["BuyerSession", "Durable workflow anchor and result snapshot", "Parent for authorization, cart, order, events"],
                ["BuyerAuthorization", "Spend, cross-sell, category, merchant, method permissions", "One per session"],
                ["Quote + Cart + CartItem", "Priced proposal and attribution source", "Items reference products"],
                ["CommerceOrder + Payment", "Provider order and both attempts", "Payments reference order"],
                ["AgentRun + AgentDecision", "Named execution and explainable choices", "Scoped to session"],
                ["AuditEvent", "Chronological evidence", "Indexed by session and time"],
                ["RevenueAttribution", "Base, final, incremental values", "One per order"],
            ],
            [41 * mm, 79 * mm, 48 * mm],
            compact=True,
        ),
        para("Durability behavior", "h2"),
        bullet("Schema creation and deterministic catalog seeding happen during API startup for the submission."),
        bullet("Explicit SQLAlchemy flush ordering preserves foreign-key correctness in PostgreSQL and SQLite tests with foreign keys enabled."),
        bullet("The in-memory session cache accelerates repeat reads. A cache miss loads the stored result snapshot and reconstructs the full typed result."),
        bullet("Neon uses a pooled TLS PostgreSQL connection string suitable for serverless API invocations."),
        callout("PRODUCTION NEXT STEP", "Before multi-tenant production, add versioned migrations, tenant/auth ownership, idempotency keys, webhook event storage, reconciliation jobs, and retention controls.", AMBER, AMBER_SOFT),
        page_break(),
    ]

    story += title_block("09", "Live audit and evidence", "A single persisted record drives the UI timeline, SSE replay, and every export format.")
    story += [
        para("Resume-capable Server-Sent Events", "h2"),
        bullet("`GET /api/sessions/{id}/events` replays events in sequence order."),
        bullet("Event IDs and the `Last-Event-ID` header let a reconnecting client continue without repeating acknowledged events."),
        bullet("The stream emits a terminal `complete` event so the UI has an explicit end state."),
        bullet("The UI uses a deterministic local replay only if the API is unavailable; persisted server evidence remains authoritative."),
        para("Integrity model", "h2"),
        para("AgentCart normalizes each event into a stable structure containing ID, actor, event type, status, summary, metadata, UTC timestamp, and elapsed seconds. Compact sorted JSON is hashed with SHA-256. The digest is included in every evidence format."),
        data_table(
            ["FORMAT", "AUDIENCE", "FORMAT GUARANTEES"],
            [
                ["PDF", "Judge, merchant, compliance", "A4 pagination, summary, policies, full event trail, disclosure, hash, page numbers"],
                ["CSV", "Excel, Sheets, BI, investigator", "UTF-8 BOM, RFC 4180-compatible quoting, CRLF rows, stable 17 columns"],
                ["JSON", "Systems, replay, integrations", "Complete nested metadata and canonical integrity information"],
            ],
            [27 * mm, 52 * mm, 89 * mm],
        ),
        para("CSV columns", "h2"),
        para("session_id, order_id, sequence, timestamp_utc, elapsed_seconds, actor, event_type, status, summary, provider, payment_method, amount_inr, policy_rules, policy_result, retry_number, metadata_json, integrity_hash", "code"),
        page_break(),
    ]

    story += title_block("10", "API reference", "The public surface is typed, inspectable through OpenAPI, and intentionally honest about protocol support.")
    api_rows = [
        ["GET", "/", "Service index"],
        ["GET", "/health", "Runtime and provider readiness"],
        ["GET", "/.well-known/agent-commerce", "Internal v1 agent-commerce manifest"],
        ["GET", "/api/catalog", "Structured catalog"],
        ["GET", "/api/catalog/{product_id}", "Product lookup"],
        ["POST", "/api/buyer/intent", "Parse bounded intent"],
        ["POST", "/api/agent/search", "Hard-filtered ranking"],
        ["POST", "/api/quotes", "Time-bounded quote"],
        ["POST", "/api/policies/check", "Buyer and merchant checks"],
        ["GET/PUT", "/api/policies", "Merchant autonomy settings"],
        ["POST", "/api/checkout", "Typed checkout workflow"],
        ["POST", "/api/demo/start", "Canonical judge flow"],
        ["GET", "/api/orders/{session_id}", "Durable result"],
        ["GET", "/api/sessions/{session_id}/events", "Resume-capable SSE"],
        ["GET", "/api/audit/{session_id}", "Audit record and hash"],
        ["GET", "/api/audit/{session_id}/export.{format}", "PDF, CSV, or JSON evidence"],
        ["GET", "/api/revenue", "Attribution summary"],
        ["GET", "/api/integrations/razorpay", "Safe configuration state"],
        ["POST", "/api/payments/razorpay/verify", "Checkout HMAC verification"],
        ["POST", "/api/webhooks/razorpay", "Raw-body webhook verification"],
    ]
    story += [
        data_table(["METHOD", "ROUTE", "PURPOSE"], api_rows, [24 * mm, 89 * mm, 55 * mm], compact=True),
        Spacer(1, 4 * mm),
        callout("PROTOCOL DISCLOSURE", "The manifest advertises `agentcart-internal-v1`. ACP, AP2, and x402 are not advertised until a real adapter and conformance suite exist.", BLUE, BLUE_SOFT),
        page_break(),
    ]

    story += title_block("11", "Frontend experience", "The workspace is designed to make the control plane legible in a 60-second demonstration.")
    story += [
        data_table(
            ["VIEW", "WHAT IT SHOWS", "WHY IT EXISTS"],
            [
                ["Landing", "Product thesis and buyer-to-Razorpay flow", "Immediate Track 01 positioning"],
                ["Dashboard", "KPIs, live transaction, recent audit events", "One-screen judging narrative"],
                ["Transaction panel", "Request, cart, policies, payment, recovery", "State changes are visible, not hidden"],
                ["Complete audit", "All 15 events, metadata, integrity/export controls", "Explainability and evidence"],
                ["AI Storefront", "Catalog/API/provider status", "Merchant agent-readiness"],
                ["Policy Center", "Buyer and merchant boundaries", "Shows controls before autonomy"],
                ["Revenue", "Attribution categories and GMV visualization", "Merchant value story"],
            ],
            [36 * mm, 69 * mm, 63 * mm],
        ),
        para("Motion design", "h2"),
        para("Framer Motion reveals each stage only when its corresponding event arrives. Motion communicates causality: intent precedes selection, policy approval precedes payment, failure precedes recovery, and attribution follows confirmation. The interface never uses animation to conceal a missing state."),
        para("Fallback behavior", "h2"),
        para("The UI calls the public API and consumes SSE. If the API is unavailable, it can replay a local deterministic trace so a presentation does not collapse; exports and server-persisted claims remain tied to successful API sessions."),
        callout("PRESENTATION TIP", "Keep the complete audit view open in a second tab. If venue connectivity becomes unstable, the visual story remains available while you clearly identify which evidence requires the API.", AMBER, AMBER_SOFT),
        page_break(),
    ]

    story += title_block("12", "Deployment and configuration", "The public system separates web, API, database, and provider trust zones.")
    story += [
        TopologyDiagram(),
        data_table(
            ["SERVICE", "PRODUCTION ADDRESS", "RESPONSIBILITY"],
            [
                ["Web", "agentcart-razorpay.vercel.app", "Next.js merchant workspace"],
                ["API", "agentcart-api.vercel.app", "FastAPI commerce gateway"],
                ["OpenAPI", "agentcart-api.vercel.app/docs", "Interactive API contract"],
                ["Database", "Neon PostgreSQL", "Durable source of truth"],
                ["Provider", "Razorpay Test Mode", "Order API and signed webhooks"],
            ],
            [31 * mm, 74 * mm, 63 * mm],
        ),
        para("Environment variables", "h2"),
        data_table(
            ["VARIABLE", "SCOPE", "PURPOSE"],
            [
                ["DATABASE_URL", "API secret", "Pooled SQLAlchemy PostgreSQL URL"],
                ["CORS_ORIGINS", "API", "Trusted browser origins"],
                ["RAZORPAY_KEY_ID", "API secret", "Test account identifier"],
                ["RAZORPAY_KEY_SECRET", "API secret", "Order creation and Checkout HMAC"],
                ["RAZORPAY_WEBHOOK_SECRET", "API secret", "Raw-body webhook HMAC"],
                ["NEXT_PUBLIC_API_URL", "Web public", "Browser API origin"],
            ],
            [54 * mm, 34 * mm, 80 * mm],
        ),
        page_break(),
    ]

    story += title_block("13", "Local operation", "Docker Compose starts the complete dependency graph with health-gated ordering.")
    story += [
        para("Quick start", "h2"),
        para("copy .env.example .env<br/>docker compose up --build", "code"),
        data_table(
            ["SERVICE", "LOCAL ADDRESS", "HEALTH BEHAVIOR"],
            [
                ["Web", "http://localhost:3000", "Waits for healthy API"],
                ["API", "http://localhost:8000", "Waits for healthy PostgreSQL"],
                ["OpenAPI", "http://localhost:8000/docs", "Generated by FastAPI"],
                ["PostgreSQL", "internal :5432", "pg_isready health check"],
            ],
            [35 * mm, 65 * mm, 68 * mm],
        ),
        para("Verification", "h2"),
        para("cd apps/api<br/>pytest -q<br/><br/>cd ../web<br/>pnpm install --frozen-lockfile<br/>pnpm build", "code"),
        para("Reset the deterministic demo", "h2"),
        para("curl -X POST http://localhost:8000/api/demo/reset", "code"),
        para("Generate artifacts", "h2"),
        para("python scripts/generate_sample_exports.py<br/>python scripts/generate_technical_handbook.py", "code"),
        callout("SECRET HYGIENE", "Do not commit `.env`. Use only test-mode Razorpay credentials. Rotate any database password, API secret, or webhook secret shown in chat, screenshots, logs, or recordings.", RED, RED_SOFT),
        page_break(),
    ]

    story += title_block("14", "Testing and quality evidence", "Automated checks focus on financial invariants and durable evidence, not just endpoint availability.")
    story += [
        data_table(
            ["AREA", "WHAT IS VERIFIED", "RISK COVERED"],
            [
                ["Financial boundaries", "Spend, approval, category, cross-sell, merchant limits", "Unauthorized or excessive value"],
                ["Inventory", "Product availability and merchant floor", "Unfulfillable sale"],
                ["Recovery", "One retry and full policy revalidation", "Retry loop or route escalation"],
                ["Attribution", "Final minus base equals INR 599", "Speculative revenue claim"],
                ["Persistence", "Cache-loss reconstruction and FK ordering", "In-memory-only evidence"],
                ["SSE", "Ordering, resume, completion", "Duplicate or incomplete live trace"],
                ["Exports", "PDF, CSV, JSON and hash contracts", "Unusable or inconsistent evidence"],
                ["Webhook", "Missing secret and invalid signature fail closed", "Unsigned provider event acceptance"],
                ["Frontend", "Production Next.js compilation", "Broken public build"],
            ],
            [38 * mm, 78 * mm, 52 * mm],
            compact=True,
        ),
        para("Verified production checks", "h2"),
        bullet("Public API health returns 200 and reports Razorpay test provider configuration."),
        bullet("A genuine Razorpay test Order ID is created through the production API."),
        bullet("A correctly signed webhook request returns 200; an invalid signature returns 401."),
        bullet("The public UI completes the full transaction narrative and exposes all three exports without browser console errors."),
        bullet("The Neon-backed session survives API restart and can be reconstructed from persistence."),
        callout("SUBMISSION STANDARD", "A top-notch demo is not only visually polished. It is honest about simulation, protects its trust boundaries, and can show durable evidence after the animation ends.", BLUE, BLUE_SOFT),
        page_break(),
    ]

    story += title_block("15", "Threat model and failure handling", "The main risks are permission expansion, provider spoofing, retry escalation, and evidence inconsistency.")
    story += [
        data_table(
            ["THREAT", "CONTROL", "RESIDUAL / NEXT STEP"],
            [
                ["Agent raises spend ceiling", "Deterministic extraction and policy maximum", "Add signed buyer authorization in production"],
                ["Cross-sell bypasses consent", "Permission + amount + category + total checks", "Add per-buyer consent receipts"],
                ["Instrument route escalation", "Allowed-method check and complete revalidation", "Require user interaction for higher-risk methods"],
                ["Unbounded retries", "One structurally available recovery", "Move retry budgets into persisted state machine"],
                ["Forged Checkout result", "Persisted order match and HMAC verification", "Add capture/status reconciliation"],
                ["Forged webhook", "Raw-body HMAC and fail-closed secret", "Persist event IDs for idempotency"],
                ["Lost audit data", "PostgreSQL durability and result snapshot", "Add backups, retention, and append-only event storage"],
                ["Export tampering", "Canonical SHA-256 digest", "Sign digests with a managed key"],
                ["Cross-tenant access", "Not in demo scope", "Add authentication, ownership, and row-level isolation"],
            ],
            [43 * mm, 72 * mm, 53 * mm],
            compact=True,
        ),
        para("Failure semantics", "h2"),
        bullet("Policy failure blocks execution; it is never converted into a lower-confidence success."),
        bullet("Provider configuration failure leaves the system in visibly labeled demo mode."),
        bullet("Webhook configuration failure returns 409 instead of accepting unsigned events."),
        bullet("Invalid signatures return 401 and are never parsed as trusted payment state."),
        bullet("The recovery story handles one known recoverable code; unknown or repeated failures stop."),
        page_break(),
    ]

    story += title_block("16", "Judge presentation script", "A clear narration makes the architecture visible without turning the demo into a code tour.")
    story += [
        data_table(
            ["TIME", "ACTION", "WHAT TO SAY"],
            [
                ["0-8s", "Open dashboard and state the buyer limit", "AgentCart makes a Razorpay merchant agent-buyable without giving an agent control of money."],
                ["8-18s", "Run demo; point to intent and selection", "The request becomes typed authorization. Hard constraints filter 68 products before ranking."],
                ["18-28s", "Point to the wrist rest and both policy panels", "The growth agent proposes INR 599, but buyer and merchant controls decide whether it can enter the cart."],
                ["28-40s", "Let UPI fail and recovery start", "This is the important moment: one recoverable failure, an already-authorized alternate method, and every policy runs again."],
                ["40-50s", "Show completion equation", "The order finishes at INR 6,098, within INR 6,500, and only INR 599 is attributed."],
                ["50-60s", "Open full trail and export PDF/CSV", "Every decision is durable, resumable, integrity-hashed, and portable for humans or analytics."],
            ],
            [20 * mm, 54 * mm, 94 * mm],
        ),
        para("Questions to answer directly", "h2"),
        bullet("Is the payment real? A genuine Razorpay test Order is created. The repeatable failure and recovery instrument outcomes are explicit simulation until Checkout/webhook confirmation."),
        bullet("Can an agent overspend? No. The spend ceiling, approval threshold, cross-sell limit, category, merchant, and payment method are deterministic checks."),
        bullet("Why SSE? It provides an ordered live trace with native reconnection and `Last-Event-ID` resume semantics."),
        bullet("Why three exports? PDF is human evidence, CSV is analysis-ready, and JSON preserves the complete machine record."),
        bullet("What would production add? Authentication, tenant isolation, migrations, idempotency, reconciliation, stronger signed authorization, and monitoring."),
        callout("CLOSING LINE", "AgentCart grows the merchant's order, survives one failure, and can prove exactly what happened - without handing financial authority to the agent.", MINT, MINT_SOFT),
        page_break(),
    ]

    story += title_block("17", "Roadmap", "The existing boundaries are designed so stronger production capabilities can be added without rewriting the commerce core.")
    story += [
        data_table(
            ["HORIZON", "CAPABILITY", "WHY IT MATTERS"],
            [
                ["P0", "Browser Razorpay Checkout and webhook-driven capture state", "Replace scripted instrument outcome with end-to-end test payment"],
                ["P0", "Authentication and tenant ownership", "Protect merchant policy, sessions, and evidence"],
                ["P0", "Idempotent checkout/webhook processing", "Prevent duplicate orders and event reprocessing"],
                ["P1", "Alembic migrations and reconciliation workers", "Operationally safe schema and provider consistency"],
                ["P1", "Policy version pinning and signed buyer grants", "Provable authorization at transaction time"],
                ["P1", "Observability, alerts, and tamper-evident log signing", "Production incident response and stronger evidence"],
                ["P2", "Verified ACP/AP2/x402 adapters", "Interoperate only after tested protocol mappings"],
                ["P2", "Catalog ingestion and merchant experimentation", "Apply the control plane to real inventory and growth programs"],
            ],
            [28 * mm, 71 * mm, 69 * mm],
        ),
        para("Architecture extension points", "h2"),
        bullet("`CommerceProtocolAdapter` isolates future protocol mappings from internal commerce contracts."),
        bullet("`PaymentProvider` isolates Razorpay and future registered providers from orchestration."),
        bullet("Typed Pydantic contracts allow an LLM proposal layer to be introduced without moving deterministic authorization into the model."),
        bullet("Durable events can feed analytics, monitoring, reconciliation, or signed evidence services."),
        page_break(),
    ]

    story += title_block("18", "Glossary and references", "Terms and primary references used to explain the project accurately.")
    story += [
        data_table(
            ["TERM", "MEANING IN AGENTCART"],
            [
                ["Authorization", "Buyer-owned limits for spend, approval, cross-sell, categories, merchants, methods, and expiry"],
                ["Policy gate", "Deterministic PASS/FAIL evaluation outside agent control"],
                ["Provider Order", "Server-created Razorpay test Order bound to an AgentCart session"],
                ["Payment outcome simulation", "Repeatable scripted instrument result used for the judge narrative; never represented as provider capture"],
                ["Recovery", "One permitted alternate-route attempt after complete revalidation"],
                ["SSE", "Server-Sent Events stream used for ordered live audit playback"],
                ["Integrity hash", "SHA-256 digest of the normalized ordered event record"],
                ["Incremental revenue", "Final order value minus base order value for an attached product"],
            ],
            [49 * mm, 119 * mm],
        ),
        para("Primary references", "h2"),
        bullet('<link href="https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps/" color="#1748B7">Razorpay Standard Checkout integration</link> - server Order creation and payment signature flow.'),
        bullet('<link href="https://razorpay.com/docs/api/orders/create/" color="#1748B7">Razorpay Orders API</link> - test Order request and currency subunits.'),
        bullet('<link href="https://razorpay.com/docs/webhooks/validate-test/" color="#1748B7">Razorpay webhook validation</link> - raw body and signature verification.'),
        bullet('<link href="https://fastapi.tiangolo.com/" color="#1748B7">FastAPI documentation</link> - typed API and OpenAPI behavior.'),
        bullet('<link href="https://docs.sqlalchemy.org/en/20/" color="#1748B7">SQLAlchemy 2 documentation</link> - persistence model and sessions.'),
        bullet('<link href="https://vercel.com/docs/frameworks/backend/fastapi" color="#1748B7">Vercel FastAPI deployment</link> - Python runtime packaging.'),
        bullet('<link href="https://neon.com/docs/connect/connect-from-any-app" color="#1748B7">Neon connection guidance</link> - pooled PostgreSQL connectivity.'),
        Spacer(1, 8 * mm),
        callout("PROJECT LINKS", "Product: agentcart-razorpay.vercel.app<br/>API: agentcart-api.vercel.app<br/>OpenAPI: agentcart-api.vercel.app/docs<br/>Repository: github.com/kh-bikash/agentcart", BLUE, BLUE_SOFT),
        Spacer(1, 15 * mm),
        para("AgentCart", "chapter"),
        para("AI commerce with permission, proof, and a graceful recovery path.", "quote"),
    ]
    return story


def generate(output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        leftMargin=17 * mm,
        rightMargin=17 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="AgentCart Technical Handbook",
        author="AgentCart",
        subject="Architecture, policy, Razorpay integration, persistence, audit evidence, deployment, and presentation guide",
        creator="AgentCart documentation generator",
    )
    doc.build(build_story(), onFirstPage=draw_cover, onLaterPages=draw_page)


if __name__ == "__main__":
    destination = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else DEFAULT_OUTPUT
    generate(destination)
    print(destination)
