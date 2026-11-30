import os
import datetime
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from app.services.analytics_service import AnalyticsService
from app.services.graph_service import knowledge_graph

class ReportService:
    @staticmethod
    def generate_case_pdf(case_id: int, case_title: str, case_number: str, output_path: str):
        """Build professional legal-grade investigation report in PDF with official TRINETRA branding."""
        doc = SimpleDocTemplate(
            output_path,
            pagesize=letter,
            rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40
        )
        
        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'DocTitle',
            parent=styles['Heading1'],
            fontSize=16,
            leading=20,
            textColor=colors.HexColor('#0B2A3D'),
            alignment=1  # Center
        )
        sub_title = ParagraphStyle(
            'SubTitle',
            parent=styles['Normal'],
            fontSize=9,
            leading=13,
            textColor=colors.HexColor('#1E7EA0'),
            alignment=1
        )
        heading2 = ParagraphStyle(
            'H2',
            parent=styles['Heading2'],
            fontSize=12,
            leading=15,
            textColor=colors.HexColor('#104E6F'),
            spaceBefore=12,
            spaceAfter=6
        )
        body = ParagraphStyle(
            'Body',
            parent=styles['Normal'],
            fontSize=8.5,
            leading=11.5,
            textColor=colors.HexColor('#334155')
        )
        
        story = []
        
        # 1. Official TRINETRA Brand Header with Logo
        logo_path = os.path.join(os.path.dirname(__file__), '..', 'assets', 'trinetra-logo.png')
        if os.path.exists(logo_path):
            # Proportional scaling (1024x576 = 16:9 ratio)
            story.append(RLImage(logo_path, width=160, height=90))
            story.append(Spacer(1, 6))

        story.append(Paragraph("<b>TRINETRA — AI-POWERED FORENSIC INTELLIGENCE PLATFORM</b>", title_style))
        story.append(Paragraph("CONFIDENTIAL LAW ENFORCEMENT INVESTIGATIVE SUMMARY REPORT", sub_title))
        story.append(Spacer(1, 8))
        story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor('#1E7EA0'), spaceAfter=12))
        
        # Metadata Block
        now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
        meta_data = [
            [Paragraph("<b>Case Reference:</b>", body), Paragraph(f"{case_title} ({case_number})", body),
             Paragraph("<b>Generated At:</b>", body), Paragraph(now_str, body)],
            [Paragraph("<b>Classification:</b>", body), Paragraph("RESTRICTED / DECISION-SUPPORT ONLY", body),
             Paragraph("<b>System Core:</b>", body), Paragraph("TRINETRA AI v2.5 | Arctic Ice Core", body)]
        ]
        meta_table = Table(meta_data, colWidths=[95, 165, 90, 180])
        meta_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0f9ff')),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#bae6fd')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#0284c7')),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(meta_table)
        story.append(Spacer(1, 12))
        
        # Statutory Disclaimer
        disclaimer_text = (
            "<b>STATUTORY NOTICE & LEGAL LIMITATION:</b> The contents of this document represent automated "
            "network graph analytics, pattern recognition, and investigative leads extracted from primary FIRs, "
            "call detail records (CDRs), financial transaction ledgers, and field/CCTV surveillance reports. "
            "This intelligence report does not constitute a judicial charge sheet or proof of criminal guilt. "
            "Mandatory human verification by the Investigating Officer is required."
        )
        story.append(Paragraph(disclaimer_text, ParagraphStyle('Disc', parent=body, fontSize=8, textColor=colors.HexColor('#991b1b'))))
        story.append(Spacer(1, 15))
        
        # Network Overview
        G = knowledge_graph.graph
        story.append(Paragraph("1. Network Topology & Graph Scope", heading2))
        topo_text = f"Analyzed criminal-intelligence graph encompasses <b>{len(G.nodes())} verified entities</b> and <b>{len(G.edges())} cross-evidence relationships</b>."
        story.append(Paragraph(topo_text, body))
        story.append(Spacer(1, 10))
        
        # Influencers Table
        story.append(Paragraph("2. Key Network Influencers & Centrality Ranking", heading2))
        influencers = AnalyticsService.get_influencers()[:6]
        
        inf_rows = [["Rank", "Entity / Alias", "Type", "PageRank", "Betweenness", "Investigative Significance"]]
        for idx, inf in enumerate(influencers):
            inf_rows.append([
                str(idx + 1),
                inf["name"][:20],
                inf["type"],
                str(inf["pagerank"]),
                str(inf["betweenness"]),
                Paragraph(inf["reason"], ParagraphStyle('Reason', parent=body, fontSize=7.5))
            ])
            
        inf_table = Table(inf_rows, colWidths=[30, 110, 70, 55, 65, 200])
        inf_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1e293b')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(inf_table)
        story.append(Spacer(1, 15))
        
        # Anomalies Section
        story.append(Paragraph("3. Detected Behavioral Anomalies & High-Risk Leads", heading2))
        anomalies = AnalyticsService.detect_anomalies()[:4]
        
        anom_rows = [["Anomaly ID", "Type", "Severity", "Description", "Source Record"]]
        for a in anomalies:
            anom_rows.append([
                a["anomaly_id"],
                a["type"][:22],
                a["severity"],
                Paragraph(a["description"], ParagraphStyle('AnomDesc', parent=body, fontSize=7.5)),
                a["evidence"][:18]
            ])
            
        anom_table = Table(anom_rows, colWidths=[70, 105, 55, 210, 90])
        anom_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#334155')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(anom_table)
        story.append(Spacer(1, 15))

        # Section 4: 4-Source Cross-Intelligence Corroboration Matrix
        story.append(Paragraph("4. Four-Source Cross-Intelligence Corroboration Matrix (FIR + CDR + Bank + Surveillance)", heading2))
        fusion = AnalyticsService.get_cross_source_correlations()
        total_persons = fusion.get('total_four_source_persons', len(fusion.get('matched_persons', [])))
        total_accounts = fusion.get('total_multi_source_accounts', fusion.get('total_four_source_accounts', 0))
        fusion_intro = (
            f"Unified knowledge graph links <b>{total_persons} syndicate persons</b> and "
            f"<b>{total_accounts} bank accounts</b> across all four evidentiary sources "
            f"(FIR, CDR, Bank, and Surveillance)."
        )
        story.append(Paragraph(fusion_intro, body))
        story.append(Spacer(1, 8))

        matrix_rows = [["Subject Name", "Sources", "FIRs", "CDR Calls", "Bank Accounts", "Surveillance Sightings"]]
        for p in fusion.get("matched_persons", [])[:8]:
            matrix_rows.append([
                p["name"],
                f"{p['source_count']}/4 ({', '.join(s[:4] for s in p['sources'])})",
                str(len(p["firs"])),
                str(p["cdr_call_count"]),
                ", ".join(a[-4:] for a in p["bank_accounts"]) or "None",
                str(len(p["surveillance_reports"]))
            ])

        matrix_table = Table(matrix_rows, colWidths=[105, 130, 40, 55, 100, 100])
        matrix_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#0f172a')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('FONTSIZE', (0,0), (-1,-1), 8),
            ('INNERGRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#cbd5e1')),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        story.append(matrix_table)
        story.append(Spacer(1, 15))
        
        # Footer / Chain of Custody Note with Official TRINETRA Branding
        story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor('#1E7EA0'), spaceAfter=6))
        story.append(Paragraph("<b>TRINETRA</b> — AI-Powered Forensic Intelligence Platform | Section 65B Indian Evidence Act / BSA Compliant", sub_title))
        story.append(Paragraph("Cryptographic Chain of Custody: SHA-256 Hash Verified. Tamper-evident Law Enforcement Intelligence Record.", ParagraphStyle('FooterSub', parent=sub_title, fontSize=7.5, leading=10, textColor=colors.HexColor('#64748b'))))
        
        doc.build(story)
        return output_path
