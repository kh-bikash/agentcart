import csv
import hashlib
import io
import json
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .schemas import AuditEvent, DemoResult


CSV_COLUMNS = [
    "session_id",
    "order_id",
    "sequence",
    "timestamp_utc",
    "elapsed_seconds",
    "actor",
    "event_type",
    "status",
    "summary",
    "provider",
    "payment_method",
    "amount_inr",
    "policy_rules",
    "policy_result",
    "retry_number",
    "metadata_json",
    "integrity_hash",
]


def audit_integrity_hash(result: DemoResult) -> str:
    normalized = [
        {
            "id": event.id,
            "actor": event.actor,
            "event_type": event.event_type,
            "status": event.status,
            "summary": event.summary,
            "metadata": event.metadata,
            "created_at": event.created_at.isoformat(),
            "offset_seconds": event.offset_seconds,
        }
        for event in result.events
    ]
    payload = json.dumps(normalized, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _payment_method(event: AuditEvent) -> str:
    method = event.metadata.get("method")
    return str(method) if method else ""


def _event_amount(event: AuditEvent, result: DemoResult) -> int | str:
    amount = event.metadata.get("amount")
    if isinstance(amount, (int, float)):
        return int(amount)
    if event.event_type in {"PAYMENT_ORDER_CREATED", "PAYMENT_SUCCESSFUL", "ORDER_CONFIRMED"}:
        return result.final_order_value
    if event.event_type in {"PRODUCT_SELECTED"}:
        return result.base_order_value
    if event.event_type in {"GROWTH_OPPORTUNITY", "REVENUE_ATTRIBUTED"}:
        return result.incremental_revenue
    return ""


def _policy_rules(event: AuditEvent) -> str:
    checks = event.metadata.get("checks")
    if not isinstance(checks, list):
        return ""
    return "|".join(str(check.get("rule", "")) for check in checks if isinstance(check, dict))


def build_audit_csv(result: DemoResult) -> bytes:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS, dialect="excel", lineterminator="\r\n", quoting=csv.QUOTE_MINIMAL)
    writer.writeheader()
    digest = audit_integrity_hash(result)
    for sequence, event in enumerate(result.events, start=1):
        writer.writerow(
            {
                "session_id": result.session_id,
                "order_id": result.order_id,
                "sequence": sequence,
                "timestamp_utc": event.created_at.astimezone(UTC).isoformat().replace("+00:00", "Z"),
                "elapsed_seconds": event.offset_seconds,
                "actor": event.actor,
                "event_type": event.event_type,
                "status": event.status,
                "summary": event.summary,
                "provider": result.provider,
                "payment_method": _payment_method(event),
                "amount_inr": _event_amount(event, result),
                "policy_rules": _policy_rules(event),
                "policy_result": event.status if "POLICY" in event.event_type else "",
                "retry_number": event.metadata.get("retry", ""),
                "metadata_json": json.dumps(event.metadata, sort_keys=True, separators=(",", ":"), default=str),
                "integrity_hash": digest,
            }
        )
    return ("\ufeff" + output.getvalue()).encode("utf-8")


def _safe(value: object) -> str:
    # Built-in PDF fonts do not reliably contain the rupee glyph. Preserve meaning
    # with the unambiguous ISO currency label instead of emitting a missing glyph.
    return escape(str(value).replace("₹", "INR "))


def build_audit_pdf(result: DemoResult) -> bytes:
    buffer = io.BytesIO()
    digest = audit_integrity_hash(result)
    generated = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=17 * mm,
        leftMargin=17 * mm,
        topMargin=21 * mm,
        bottomMargin=18 * mm,
        title=f"AgentCart Audit Report - {result.session_id}",
        author="AgentCart",
        subject="Policy-gated agent commerce transaction audit",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Brand", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=19, leading=22, textColor=colors.HexColor("#101828"), spaceAfter=2))
    styles.add(ParagraphStyle(name="Eyebrow", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=7, leading=9, textColor=colors.HexColor("#2563EB"), tracking=1.2, spaceAfter=5))
    styles.add(ParagraphStyle(name="Section", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#101828"), spaceBefore=12, spaceAfter=7))
    styles.add(ParagraphStyle(name="BodySmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.5, leading=11, textColor=colors.HexColor("#475467")))
    styles.add(ParagraphStyle(name="BodyTiny", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.5, leading=9, textColor=colors.HexColor("#667085")))
    styles.add(ParagraphStyle(name="Value", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=13, leading=15, textColor=colors.HexColor("#101828")))
    styles.add(ParagraphStyle(name="RightTiny", parent=styles["BodyTiny"], alignment=TA_RIGHT))

    story = [
        Paragraph("AGENTCART / TRANSACTION AUDIT", styles["Eyebrow"]),
        Paragraph("Commerce decision record", styles["Brand"]),
        Paragraph("A complete, bounded, policy-checked record of an autonomous buyer transaction.", styles["BodySmall"]),
        Spacer(1, 9),
    ]

    simulated_label = "SIMULATED PAYMENT OUTCOME" if result.simulated else "PROVIDER CONFIRMED"
    summary = Table(
        [
            [Paragraph("STATUS", styles["Eyebrow"]), Paragraph("ORDER VALUE", styles["Eyebrow"]), Paragraph("INCREMENTAL REVENUE", styles["Eyebrow"]), Paragraph("PAYMENT", styles["Eyebrow"])],
            [Paragraph(result.status, styles["Value"]), Paragraph(f"INR {result.final_order_value:,}", styles["Value"]), Paragraph(f"+ INR {result.incremental_revenue:,}", styles["Value"]), Paragraph(simulated_label, styles["BodySmall"])],
        ],
        colWidths=[39 * mm, 39 * mm, 45 * mm, 50 * mm],
        rowHeights=[8 * mm, 14 * mm],
    )
    summary.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")), ("BOX", (0, 0), (-1, -1), .6, colors.HexColor("#DDE3EA")), ("INNERGRID", (0, 0), (-1, -1), .4, colors.HexColor("#E7EBF0")), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8)]))
    story.extend([summary, Paragraph("Transaction identity", styles["Section"])])
    identity_rows = [
        ["Session ID", result.session_id, "Order ID", result.order_id],
        ["Merchant", "Demo Electronics", "Provider", result.provider],
        ["Generated", generated, "Integrity", digest[:16] + "..."],
    ]
    identity = Table(identity_rows, colWidths=[27 * mm, 59 * mm, 25 * mm, 62 * mm])
    identity.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 7), ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#475467")), ("BOTTOMPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 5), ("LINEBELOW", (0, 0), (-1, -2), .35, colors.HexColor("#EAECF0"))]))
    story.extend([identity, Paragraph("Commerce decision", styles["Section"])])
    commerce = Table(
        [
            [Paragraph("BASE PRODUCT", styles["Eyebrow"]), Paragraph("CONTEXTUAL CROSS-SELL", styles["Eyebrow"]), Paragraph("WHY IT PASSED", styles["Eyebrow"])],
            [Paragraph(f"<b>{_safe(result.selection.product.name)}</b><br/>INR {result.base_order_value:,}<br/>Match {result.selection.match_score:.0%}", styles["BodySmall"]), Paragraph(f"<b>{_safe(result.growth.recommended_product.name if result.growth.recommended_product else 'None')}</b><br/>INR {result.incremental_revenue:,}<br/>Attach probability {result.growth.expected_attach_probability:.0%}", styles["BodySmall"]), Paragraph(_safe(result.growth.decision_summary), styles["BodySmall"])],
        ],
        colWidths=[46 * mm, 52 * mm, 75 * mm],
    )
    commerce.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#EFF5FF")), ("BOX", (0, 0), (-1, -1), .5, colors.HexColor("#D8E2F1")), ("INNERGRID", (0, 0), (-1, -1), .35, colors.HexColor("#E4EAF2")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 7), ("RIGHTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    story.append(commerce)

    story.append(Paragraph("Policy results", styles["Section"]))
    policy_rows = [[Paragraph("OWNER", styles["Eyebrow"]), Paragraph("RULE", styles["Eyebrow"]), Paragraph("RESULT", styles["Eyebrow"]), Paragraph("DETAIL", styles["Eyebrow"])]]
    for owner, decision in (("Buyer", result.buyer_policy), ("Merchant", result.merchant_policy)):
        for check in decision.checks:
            policy_rows.append([Paragraph(owner, styles["BodyTiny"]), Paragraph(_safe(check.rule.replace("_", " ").title()), styles["BodyTiny"]), Paragraph(_safe(check.result), styles["BodyTiny"]), Paragraph(_safe(check.detail), styles["BodyTiny"])])
    policy = Table(policy_rows, colWidths=[20 * mm, 43 * mm, 22 * mm, 88 * mm], repeatRows=1)
    policy.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101828")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("BOX", (0, 0), (-1, -1), .4, colors.HexColor("#D0D5DD")), ("LINEBELOW", (0, 1), (-1, -2), .3, colors.HexColor("#EAECF0")), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    story.extend([policy, PageBreak(), Paragraph("Complete audit trail", styles["Section"])])

    event_rows = [[Paragraph("TIME", styles["Eyebrow"]), Paragraph("ACTOR / EVENT", styles["Eyebrow"]), Paragraph("STATUS", styles["Eyebrow"]), Paragraph("EXPLANATION", styles["Eyebrow"])]]
    for event in result.events:
        event_rows.append(
            [
                Paragraph(f"+{event.offset_seconds}s<br/>{event.created_at.astimezone(UTC).strftime('%H:%M:%S')}", styles["BodyTiny"]),
                Paragraph(f"<b>{_safe(event.actor)}</b><br/>{_safe(event.event_type.replace('_', ' ').title())}", styles["BodyTiny"]),
                Paragraph(_safe(event.status), styles["BodyTiny"]),
                Paragraph(_safe(event.summary), styles["BodyTiny"]),
            ]
        )
    events_table = Table(event_rows, colWidths=[25 * mm, 48 * mm, 24 * mm, 76 * mm], repeatRows=1)
    events_table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#101828")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("BOX", (0, 0), (-1, -1), .4, colors.HexColor("#D0D5DD")), ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F9FAFB")]), ("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.extend([events_table, Spacer(1, 10), KeepTogether([Paragraph("Integrity and disclosure", styles["Section"]), Paragraph(f"SHA-256: {_safe(digest)}", styles["BodyTiny"]), Spacer(1, 3), Paragraph("This report distinguishes provider-created orders from deterministic payment-outcome simulation. No payment secret, buyer credential, or private model reasoning is included.", styles["BodySmall"])])])

    def footer(canvas, document):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor("#D0D5DD"))
        canvas.setLineWidth(.4)
        canvas.line(17 * mm, 12 * mm, 193 * mm, 12 * mm)
        canvas.setFont("Helvetica", 6.5)
        canvas.setFillColor(colors.HexColor("#667085"))
        canvas.drawString(17 * mm, 8 * mm, f"AgentCart audit / {result.session_id}")
        canvas.drawRightString(193 * mm, 8 * mm, f"Page {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
