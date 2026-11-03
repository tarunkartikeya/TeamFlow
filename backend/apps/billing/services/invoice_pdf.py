import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

def generate_invoice_pdf_buffer(invoice):
    """
    Generates a professional PDF invoice using ReportLab.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=24,
        leading=28,
        textColor=colors.HexColor('#0F172A')
    )
    subtitle_style = ParagraphStyle(
        'DocSubtitle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#64748B')
    )
    meta_style = ParagraphStyle(
        'MetaStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=colors.HexColor('#1E293B')
    )

    elements = []

    # Header Table: Brand & Invoice Meta
    header_data = [
        [
            Paragraph("<b>TEAMFLOW</b><br/><font color='#64748B' size=9>Enterprise B2B SaaS Platform</font>", title_style),
            Paragraph(f"<b>INVOICE</b><br/><font color='#64748B' size=9>#{invoice.invoice_number}<br/>Date: {invoice.created_at.strftime('%b %d, %Y')}<br/>Status: <b>{invoice.status}</b></font>", meta_style)
        ]
    ]
    header_table = Table(header_data, colWidths=[300, 240])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
    ]))
    elements.append(header_table)
    elements.append(Spacer(1, 25))

    # Billed To Section
    bill_data = [
        [
            Paragraph("<b>BILLED TO:</b>", meta_style),
            Paragraph("<b>PAYMENT DETAILS:</b>", meta_style)
        ],
        [
            Paragraph(f"<b>{invoice.organization.name}</b><br/>Workspace ID: {invoice.organization.id}<br/>Period: {invoice.billing_period_start.strftime('%b %d')} - {invoice.billing_period_end.strftime('%b %d, %Y')}", subtitle_style),
            Paragraph(f"Currency: {invoice.currency.upper()}<br/>Payment Status: {invoice.status}<br/>Gateway: Stripe Payments", subtitle_style)
        ]
    ]
    bill_table = Table(bill_data, colWidths=[300, 240])
    bill_table.setStyle(TableStyle([
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(bill_table)
    elements.append(Spacer(1, 20))

    # Line Items Table
    items_data = [
        [
            Paragraph("<b>Description</b>", meta_style),
            Paragraph("<b>Qty</b>", meta_style),
            Paragraph("<b>Unit Price</b>", meta_style),
            Paragraph("<b>Total</b>", meta_style)
        ]
    ]

    items_list = list(invoice.items.all()) if hasattr(invoice.items, 'all') else list(invoice.items)
    if items_list:
        for item in items_list:
            items_data.append([
                Paragraph(item.description, subtitle_style),
                Paragraph(str(item.quantity), subtitle_style),
                Paragraph(f"${item.unit_price:.2f}", subtitle_style),
                Paragraph(f"${item.total_amount:.2f}", subtitle_style)
            ])
    else:
        items_data.append([
            Paragraph("Subscription Plan Tier Fee", subtitle_style),
            Paragraph("1", subtitle_style),
            Paragraph(f"${invoice.amount_due:.2f}", subtitle_style),
            Paragraph(f"${invoice.amount_due:.2f}", subtitle_style)
        ])

    items_table = Table(items_data, colWidths=[300, 60, 90, 90])
    items_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#F1F5F9')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.HexColor('#0F172A')),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#E2E8F0')),
    ]))
    elements.append(items_table)
    elements.append(Spacer(1, 15))

    # Total Summary Table
    total_data = [
        ["Subtotal:", f"${invoice.amount_due:.2f}"],
        ["Tax (0%):", "$0.00"],
        ["Total Amount Due:", f"${invoice.amount_due:.2f}"],
        ["Amount Paid:", f"${invoice.amount_paid:.2f}"],
    ]
    total_table = Table(total_data, colWidths=[450, 90])
    total_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'RIGHT'),
        ('FONTNAME', (0, 2), (-1, 2), 'Helvetica-Bold'),
        ('TEXTCOLOR', (0, 2), (-1, 2), colors.HexColor('#0F172A')),
        ('LINEABOVE', (0, 2), (-1, 2), 1, colors.HexColor('#0F172A')),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    elements.append(total_table)
    elements.append(Spacer(1, 40))

    # Footer Notice
    footer_text = Paragraph(
        "<font color='#94A3B8' size=8>Thank you for choosing TEAMFLOW! Questions about this invoice? Contact billing@teamflow.io.</font>",
        subtitle_style
    )
    elements.append(footer_text)

    doc.build(elements)
    buffer.seek(0)
    return buffer
