from io import BytesIO
from datetime import datetime

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT, TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)


# ==========================================
# COLORS
# ==========================================

PRIMARY = colors.HexColor("#2563eb")
DARK = colors.HexColor("#0f172a")
SECONDARY = colors.HexColor("#64748b")
LIGHT_BG = colors.HexColor("#eff6ff")
TABLE_BG = colors.HexColor("#f8fafc")
BORDER = colors.HexColor("#e2e8f0")
SUCCESS = colors.HexColor("#15803d")


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def format_currency(value):
    return f"Rs. {float(value or 0):,.2f}"


def safe_text(value, default="N/A"):
    if value is None or str(value).strip() == "":
        value = default

    return escape(str(value))


def format_invoice_date(value):

    if isinstance(value, datetime):
        invoice_date = value

    elif isinstance(value, str):

        try:
            invoice_date = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        except ValueError:
            return value

    else:
        return "N/A"

    return invoice_date.strftime("%d %B %Y, %I:%M %p")


# ==========================================
# PAGE FOOTER
# ==========================================

def add_page_footer(canvas, document):

    canvas.saveState()

    page_width, _ = A4

    canvas.setStrokeColor(BORDER)
    canvas.setLineWidth(0.6)

    canvas.line(
        40,
        30,
        page_width - 40,
        30
    )

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(SECONDARY)

    canvas.drawString(
        40,
        18,
        "Thank you for shopping with us!"
    )

    canvas.drawRightString(
        page_width - 40,
        18,
        f"Page {document.page}"
    )

    canvas.restoreState()


# ==========================================
# GENERATE INVOICE PDF
# ==========================================

def generate_invoice_pdf(bill):

    buffer = BytesIO()

    document = SimpleDocTemplate(

        buffer,

        pagesize=A4,

        rightMargin=40,
        leftMargin=40,

        topMargin=40,
        bottomMargin=50

    )

    elements = []

    styles = getSampleStyleSheet()


    # ======================================
    # TEXT STYLES
    # ======================================

    shop_name_style = ParagraphStyle(

        "ShopName",

        parent=styles["Title"],

        fontName="Helvetica-Bold",
        fontSize=23,

        leading=28,

        textColor=DARK,

        alignment=TA_LEFT,

        spaceAfter=4

    )


    shop_description_style = ParagraphStyle(

        "ShopDescription",

        parent=styles["Normal"],

        fontSize=9,

        textColor=SECONDARY

    )


    invoice_title_style = ParagraphStyle(

        "InvoiceTitle",

        parent=styles["Title"],

        fontName="Helvetica-Bold",

        fontSize=25,

        leading=30,

        alignment=TA_RIGHT,

        textColor=PRIMARY

    )


    invoice_number_style = ParagraphStyle(

        "InvoiceNumber",

        parent=styles["Normal"],

        fontSize=9,

        alignment=TA_RIGHT,

        textColor=SECONDARY

    )


    section_heading_style = ParagraphStyle(

        "SectionHeading",

        parent=styles["Heading2"],

        fontName="Helvetica-Bold",

        fontSize=11,

        leading=14,

        textColor=DARK,

        spaceAfter=8

    )


    label_style = ParagraphStyle(

        "Label",

        parent=styles["Normal"],

        fontSize=8,

        textColor=SECONDARY,

        leading=11

    )


    value_style = ParagraphStyle(

        "Value",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=9,

        textColor=DARK,

        leading=13

    )


    product_style = ParagraphStyle(

        "Product",

        parent=styles["Normal"],

        fontSize=8.5,

        leading=12,

        textColor=DARK

    )


    table_header_style = ParagraphStyle(

        "TableHeader",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=8,

        textColor=colors.white,

        leading=10

    )


    summary_label_style = ParagraphStyle(

        "SummaryLabel",

        parent=styles["Normal"],

        fontSize=9,

        textColor=SECONDARY

    )


    summary_value_style = ParagraphStyle(

        "SummaryValue",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=9,

        alignment=TA_RIGHT,

        textColor=DARK

    )


    grand_total_label_style = ParagraphStyle(

        "GrandTotalLabel",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=11,

        textColor=colors.white

    )


    grand_total_value_style = ParagraphStyle(

        "GrandTotalValue",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=12,

        alignment=TA_RIGHT,

        textColor=colors.white

    )


    # ======================================
    # INVOICE HEADER
    # ======================================

    shop_details = [

        Paragraph(
            "SHOPKEEPER",
            shop_name_style
        ),

        Paragraph(
            "Sales &amp; Inventory Management",
            shop_description_style
        )

    ]


    invoice_details = [

        Paragraph(
            "INVOICE",
            invoice_title_style
        ),

        Paragraph(
            f"<b>{safe_text(bill.get('bill_number'))}</b>",
            invoice_number_style
        )

    ]


    header_table = Table(

        [[shop_details, invoice_details]],

        colWidths=[260, 255]

    )


    header_table.setStyle(

        TableStyle([

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("ALIGN", (1, 0), (1, 0), "RIGHT"),

            ("LEFTPADDING", (0, 0), (-1, -1), 0),

            ("RIGHTPADDING", (0, 0), (-1, -1), 0),

            ("TOPPADDING", (0, 0), (-1, -1), 5),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 12)

        ])

    )


    elements.append(header_table)

    elements.append(Spacer(1, 10))

    elements.append(

        HRFlowable(

            width="100%",

            thickness=1.2,

            color=PRIMARY,

            spaceAfter=20

        )

    )


    # ======================================
    # CUSTOMER AND INVOICE INFORMATION
    # ======================================

    elements.append(

        Paragraph(
            "BILLING INFORMATION",
            section_heading_style
        )

    )


    customer_name = safe_text(
        bill.get("customer_name"),
        "Walk-in Customer"
    )

    customer_phone = safe_text(
        bill.get("customer_phone"),
        "Not provided"
    )

    invoice_date = safe_text(
        format_invoice_date(bill.get("created_at"))
    )


    information_data = [

        [

            Paragraph("CUSTOMER NAME", label_style),

            Paragraph("PHONE NUMBER", label_style),

            Paragraph("INVOICE DATE", label_style)

        ],

        [

            Paragraph(customer_name, value_style),

            Paragraph(customer_phone, value_style),

            Paragraph(invoice_date, value_style)

        ]

    ]


    information_table = Table(

        information_data,

        colWidths=[180, 155, 180]

    )


    information_table.setStyle(

        TableStyle([

            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),

            ("BOX", (0, 0), (-1, -1), 0.6, BORDER),

            ("VALIGN", (0, 0), (-1, -1), "TOP"),

            ("LEFTPADDING", (0, 0), (-1, -1), 10),

            ("RIGHTPADDING", (0, 0), (-1, -1), 10),

            ("TOPPADDING", (0, 0), (-1, -1), 9),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 9)

        ])

    )


    elements.append(information_table)

    elements.append(Spacer(1, 25))


    # ======================================
    # PURCHASED PRODUCTS
    # ======================================

    elements.append(

        Paragraph(
            "PURCHASED ITEMS",
            section_heading_style
        )

    )


    table_data = [

        [

            Paragraph("#", table_header_style),

            Paragraph("PRODUCT", table_header_style),

            Paragraph("QTY", table_header_style),

            Paragraph("UNIT PRICE", table_header_style),

            Paragraph("TOTAL", table_header_style)

        ]

    ]


    items = bill.get("items", [])


    for index, item in enumerate(items, start=1):

        product_name = safe_text(
            item.get("product_name"),
            "Product"
        )

        quantity = int(item.get("quantity", 0))

        unit_price = format_currency(
            item.get("unit_price", 0)
        )

        total_price = format_currency(
            item.get("total_price", 0)
        )


        table_data.append([

            Paragraph(str(index), product_style),

            Paragraph(product_name, product_style),

            Paragraph(str(quantity), product_style),

            Paragraph(unit_price, product_style),

            Paragraph(total_price, product_style)

        ])


    product_table = Table(

        table_data,

        colWidths=[30, 190, 45, 110, 140],

        repeatRows=1,

        splitByRow=1

    )


    product_table.setStyle(

        TableStyle([

            # Header

            ("BACKGROUND", (0, 0), (-1, 0), PRIMARY),

            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),

            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),


            # Product alignment

            ("ALIGN", (0, 1), (0, -1), "CENTER"),

            ("ALIGN", (2, 1), (-1, -1), "RIGHT"),


            # Borders

            ("LINEBELOW", (0, 0), (-1, 0), 1, PRIMARY),

            ("LINEBELOW", (0, 1), (-1, -1), 0.5, BORDER),


            # Row background

            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [

                colors.white,

                TABLE_BG

            ]),


            # Padding

            ("LEFTPADDING", (0, 0), (-1, -1), 8),

            ("RIGHTPADDING", (0, 0), (-1, -1), 8),

            ("TOPPADDING", (0, 0), (-1, -1), 10),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 10)

        ])

    )


    elements.append(product_table)

    elements.append(Spacer(1, 25))


    # ======================================
    # PAYMENT SUMMARY
    # ======================================

    subtotal = float(bill.get("subtotal", 0) or 0)

    discount = float(bill.get("discount", 0) or 0)

    total_amount = float(bill.get("total_amount", 0) or 0)


    summary_data = [

        [

            Paragraph("Subtotal", summary_label_style),

            Paragraph(
                format_currency(subtotal),
                summary_value_style
            )

        ],

        [

            Paragraph("Discount", summary_label_style),

            Paragraph(
                format_currency(discount),
                summary_value_style
            )

        ]

    ]


    summary_table = Table(

        summary_data,

        colWidths=[385, 130]

    )


    summary_table.setStyle(

        TableStyle([

            ("ALIGN", (1, 0), (1, -1), "RIGHT"),

            ("LEFTPADDING", (0, 0), (-1, -1), 10),

            ("RIGHTPADDING", (0, 0), (-1, -1), 10),

            ("TOPPADDING", (0, 0), (-1, -1), 8),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),

            ("LINEBELOW", (0, 0), (-1, -1), 0.5, BORDER)

        ])

    )


    elements.append(summary_table)

    elements.append(Spacer(1, 8))


    grand_total_data = [[

        Paragraph(
            "GRAND TOTAL",
            grand_total_label_style
        ),

        Paragraph(
            format_currency(total_amount),
            grand_total_value_style
        )

    ]]


    grand_total_table = Table(

        grand_total_data,

        colWidths=[385, 130]

    )


    grand_total_table.setStyle(

        TableStyle([

            ("BACKGROUND", (0, 0), (-1, -1), PRIMARY),

            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),

            ("LEFTPADDING", (0, 0), (-1, -1), 12),

            ("RIGHTPADDING", (0, 0), (-1, -1), 12),

            ("TOPPADDING", (0, 0), (-1, -1), 12),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 12)

        ])

    )


    elements.append(grand_total_table)

    elements.append(Spacer(1, 40))


    # ======================================
    # THANK YOU SECTION
    # ======================================

    thank_you_style = ParagraphStyle(

        "ThankYou",

        parent=styles["Normal"],

        fontName="Helvetica-Bold",

        fontSize=15,

        alignment=TA_CENTER,

        textColor=PRIMARY,

        spaceAfter=7

    )


    footer_message_style = ParagraphStyle(

        "FooterMessage",

        parent=styles["Normal"],

        fontSize=9,

        alignment=TA_CENTER,

        textColor=SECONDARY,

        leading=14

    )


    elements.append(

        Paragraph(
            "Thank You!",
            thank_you_style
        )

    )


    elements.append(

        Paragraph(

            "Thank you for shopping with us.<br/>"
            "We appreciate your business!",

            footer_message_style

        )

    )


    # ======================================
    # BUILD PDF
    # ======================================

    document.build(

        elements,

        onFirstPage=add_page_footer,

        onLaterPages=add_page_footer

    )


    buffer.seek(0)

    return buffer