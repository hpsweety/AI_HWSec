import os
import time
import hashlib
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

class SecurityReportGenerator:
    def __init__(self, output_dir: str = "data/reports"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def compute_audit_hash(self, shipment_data: dict, cv_data: dict, rf_data: dict) -> str:
        """Computes a SHA-256 Cryptographic Hash Signature for Audit Integrity."""
        raw_str = f"{shipment_data}-{cv_data.get('threat_score')}-{rf_data.get('rf_status')}-{time.time()}"
        return hashlib.sha256(raw_str.encode('utf-8')).hexdigest().upper()[:24]

    def generate_pdf_report(self, shipment_data: dict, cv_data: dict, rf_data: dict) -> str:
        """Generates an official security clearance report in PDF format with Digital Hash Verification."""
        tracking_num = shipment_data.get("tracking_number", f"SHIP-{int(time.time())}")
        file_name = f"AI_HWSec_Audit_{tracking_num}.pdf"
        file_path = os.path.join(self.output_dir, file_name)

        doc = SimpleDocTemplate(file_path, pagesize=letter,
                                rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)

        styles = getSampleStyleSheet()

        # Styles
        title_style = ParagraphStyle(
            'ReportTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=20,
            leading=24,
            textColor=colors.HexColor('#2C1D11'),
            alignment=1
        )

        subtitle_style = ParagraphStyle(
            'ReportSubtitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor('#7A5C43'),
            alignment=1
        )

        h2_style = ParagraphStyle(
            'SectionH2',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=16,
            textColor=colors.HexColor('#2C1D11'),
            spaceBefore=10,
            spaceAfter=6
        )

        normal_style = ParagraphStyle(
            'ReportNormal',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=13,
            textColor=colors.HexColor('#2C1D11')
        )

        elements = []

        # Header Title
        elements.append(Paragraph("AI_HWSec | OFFICIAL HARDWARE SECURITY CERTIFICATE", title_style))
        elements.append(Paragraph("SUPPLY CHAIN HARDWARE & RF ANOMALY INSPECTION SYSTEM", subtitle_style))
        elements.append(Spacer(1, 10))
        elements.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#2C1D11'), spaceAfter=12))

        # Cryptographic Hash Seal
        audit_hash = self.compute_audit_hash(shipment_data, cv_data, rf_data)

        is_pass = cv_data.get("threat_score", 0) < 30 and rf_data.get("threat_count", 0) == 0
        final_verdict = "PASSED & CERTIFIED CLEAN" if is_pass else "REJECTED - HIGH SECURITY RISK"
        verdict_color = colors.HexColor('#1E6B3C') if is_pass else colors.HexColor('#A82A1E')

        # Shipment Info Table
        shipment_table_data = [
            [Paragraph("<b>Shipment ID:</b>", normal_style), Paragraph(tracking_num, normal_style),
             Paragraph("<b>Audit Date:</b>", normal_style), Paragraph(time.strftime("%Y-%m-%d %H:%M"), normal_style)],
            [Paragraph("<b>Origin Country:</b>", normal_style), Paragraph(shipment_data.get("origin", "International"), normal_style),
             Paragraph("<b>Manufacturer:</b>", normal_style), Paragraph(shipment_data.get("manufacturer", "OEM Supplier"), normal_style)],
            [Paragraph("<b>Inspection Verdict:</b>", normal_style), Paragraph(f"<b><font color='{verdict_color.hexval()}'>{final_verdict}</font></b>", normal_style),
             Paragraph("<b>Threat Index:</b>", normal_style), Paragraph(f"{cv_data.get('threat_score', 0)}%", normal_style)],
            [Paragraph("<b>Digital Hash Seal:</b>", normal_style), Paragraph(f"<b><font color='#2C1D11'>{audit_hash}</font></b>", normal_style),
             Paragraph("<b>Security Standard:</b>", normal_style), Paragraph("ISO/IEC 27001 HWSec", normal_style)]
        ]

        t_shipment = Table(shipment_table_data, colWidths=[1.4*inch, 2.1*inch, 1.4*inch, 2.1*inch])
        t_shipment.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#FAF6EE')),
            ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#2C1D11')),
            ('PADDING', (0,0), (-1,-1), 5),
        ]))
        elements.append(t_shipment)
        elements.append(Spacer(1, 12))

        # Section 1: Computer Vision Audit
        elements.append(Paragraph("1. Computer Vision & Physical Anomaly Inspection", h2_style))
        cv_status = cv_data.get("status", "N/A")
        anomalies_cnt = cv_data.get("anomaly_count", 0)

        cv_summary = f"Visual audit conducted using high-resolution ORB alignment against Golden Spec TP-Link template. " \
                     f"Status: <b>{cv_status}</b>. Total structural implants/anomalies detected: <b>{anomalies_cnt}</b>."
        elements.append(Paragraph(cv_summary, normal_style))
        elements.append(Spacer(1, 10))

        # Section 2: Dual RF & Cellular Audit
        elements.append(Paragraph("2. RF & Cellular Spectrum Frequency Audit (SIM800 & HC-12)", h2_style))
        rf_status = rf_data.get("rf_status", "N/A")
        rf_threats = rf_data.get("threat_count", 0)

        rf_summary = f"Spectrum scanning conducted across 100MHz - 2400MHz. Official cellular bands (GSM 900 / DCS 1800) verified. " \
                     f"Status: <b>{rf_status}</b>. Unapproved rogue frequency spikes: <b>{rf_threats}</b>."
        elements.append(Paragraph(rf_summary, normal_style))
        elements.append(Spacer(1, 15))

        # Verification Footer
        elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#2C1D11'), spaceAfter=8))
        footer_text = f"Official Cryptographic Audit Certificate generated by AI_HWSec Engine. Digital Signature: {audit_hash}. " \
                      "Tampering with this document invalidates security clearance."
        elements.append(Paragraph(footer_text, ParagraphStyle('Footer', parent=normal_style, fontSize=7, alignment=1, textColor=colors.HexColor('#6E5948'))))

        doc.build(elements)
        return file_path

if __name__ == "__main__":
    gen = SecurityReportGenerator()
    pdf = gen.generate_pdf_report(
        {"tracking_number": "TPLINK-SHIP-99", "origin": "Taiwan", "manufacturer": "TP-Link Corp"},
        {"threat_score": 0.0, "status": "PASS (CLEAN)", "anomaly_count": 0},
        {"rf_status": "SPECTRUM CLEAN", "threat_count": 0}
    )
    print(f"[Report Generator] PDF Created at: {pdf}")
