from io import BytesIO
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


def generate_invoice_pdf(bill):

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    elements = []

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "InvoiceTitle",
        parent=styles["Title"],
        fontSize=24,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#2563eb"),
        spaceAfter=20
    )

    heading_style = ParagraphStyle(
        "Heading",
        parent=styles["Heading2"],
        fontSize=12,
        textColor=colors.HexColor("#1e293b")
    )

    # Invoice title
    elements.append(
        Paragraph("TAX INVOICE", title_style)
    )

    elements.append(Spacer(1, 10))

    # Invoice information
    invoice_data = [
        ["Invoice Number:", bill["bill_number"]],
        [
            "Invoice Date:",
            bill["created_at"].strftime("%d-%m-%Y")
        ],
        [
            "Customer Name:",
            bill.get("customer_name") or "Walk-in Customer"
        ],
        [
            "Customer Phone:",
            bill.get("customer_phone") or "N/A"
        ]
    ]

    invoice_table = Table(
        invoice_data,
        colWidths=[130, 350]
    )

    invoice_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (0, -1),
             colors.HexColor("#eff6ff")),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.lightgrey),
            ("PADDING", (0, 0), (-1, -1), 8),
            ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ])
    )

    elements.append(invoice_table)

    elements.append(Spacer(1, 25))

    elements.append(
        Paragraph("Purchased Items", heading_style)
    )

    elements.append(Spacer(1, 10))

    # Product table
    table_data = [
        ["Product", "Quantity", "Unit Price", "Total"]
    ]

    for item in bill["items"]:

        table_data.append([
            item["product_name"],
            str(item["quantity"]),
            f"Rs. {item['unit_price']:.2f}",
            f"Rs. {item['total_price']:.2f}"
        ])

    product_table = Table(
        table_data,
        colWidths=[200, 75, 100, 105],
        repeatRows=1
    )

    product_table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#2563eb")
            ),
            (
                "TEXTCOLOR",
                (0, 0),
                (-1, 0),
                colors.white
            ),
            (
                "FONTNAME",
                (0, 0),
                (-1, 0),
                "Helvetica-Bold"
            ),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.5,
                colors.lightgrey
            ),
            (
                "ALIGN",
                (1, 1),
                (-1, -1),
                "RIGHT"
            ),
            (
                "PADDING",
                (0, 0),
                (-1, -1),
                9
            ),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#f8fafc")
                ]
            )
        ])
    )

    elements.append(product_table)

    elements.append(Spacer(1, 25))

    # Amount summary
    amount_data = [
        ["Subtotal:", f"Rs. {bill['subtotal']:.2f}"],
        ["Discount:", f"Rs. {bill['discount']:.2f}"],
        ["Grand Total:", f"Rs. {bill['total_amount']:.2f}"]
    ]

    amount_table = Table(
        amount_data,
        colWidths=[350, 130]
    )

    amount_table.setStyle(
        TableStyle([
            ("ALIGN", (1, 0), (1, -1), "RIGHT"),
            ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
            ("FONTNAME", (0, 2), (-1, 2), "Helvetica-Bold"),
            ("FONTSIZE", (0, 2), (-1, 2), 13),
            ("TEXTCOLOR", (0, 2), (-1, 2),
             colors.HexColor("#2563eb")),
            ("LINEABOVE", (0, 2), (-1, 2), 1, colors.black),
            ("PADDING", (0, 0), (-1, -1), 8)
        ])
    )

    elements.append(amount_table)

    elements.append(Spacer(1, 50))

    footer_style = ParagraphStyle(
        "Footer",
        parent=styles["Normal"],
        alignment=TA_CENTER,
        textColor=colors.grey,
        fontSize=10
    )

    elements.append(
        Paragraph(
            "Thank you for shopping with us!",
            footer_style
        )
    )

    document.build(elements)

    buffer.seek(0)

    return buffer