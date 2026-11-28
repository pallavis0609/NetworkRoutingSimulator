"""
reports.py – Simulation history management and report export.

Maintains an aggregated event log and can export it as CSV or PDF.
PDF generation uses reportlab (pure-Python, no external tools required).
"""

import io
import pandas as pd
from datetime import datetime
from typing import List


# ---------------------------------------------------------------------------
# Report manager
# ---------------------------------------------------------------------------

class ReportManager:
    """
    Maintains a unified event log across all simulation types and provides
    export functionality (CSV and PDF).
    """

    EVENT_TYPES = {
        "packet_transmission": "📦 Packet Transmission",
        "algorithm_comparison": "🔀 Algorithm Comparison",
        "failure_event": "⚠️ Failure Event",
        "topology_change": "🗺️ Topology Change",
        "routing_table": "📋 Routing Table Update",
    }

    def __init__(self):
        self.events: List[dict] = []

    def add_event(self, event_type: str, summary: str, details: dict = None) -> None:
        """
        Append an event to the history log.

        Parameters
        ----------
        event_type : str
            One of the keys in EVENT_TYPES.
        summary : str
            Short one-line description of the event.
        details : dict, optional
            Additional metadata stored with the event.
        """
        self.events.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "event_type": event_type,
            "type_label": self.EVENT_TYPES.get(event_type, event_type),
            "summary": summary,
            "details": str(details) if details else "",
        })

    def get_history_df(self, event_type_filter: str = "All") -> pd.DataFrame:
        """
        Return event history as a DataFrame, optionally filtered by event type.
        """
        df = pd.DataFrame(self.events, columns=[
            "timestamp", "event_type", "type_label", "summary", "details"
        ])
        if event_type_filter != "All" and not df.empty:
            df = df[df["type_label"] == event_type_filter]
        return df if not df.empty else pd.DataFrame(
            columns=["timestamp", "type_label", "summary", "details"]
        )

    def export_csv(self) -> bytes:
        """
        Export the full event history as CSV bytes.

        Returns
        -------
        bytes suitable for st.download_button.
        """
        df = self.get_history_df()
        return df.to_csv(index=False).encode("utf-8")

    def export_pdf(
        self,
        topology_summary: str = "",
        packet_stats: dict = None,
    ) -> bytes:
        """
        Generate a PDF report using reportlab.

        Returns
        -------
        bytes suitable for st.download_button.
        """
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib import colors
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import (
                SimpleDocTemplate, Paragraph, Spacer, Table,
                TableStyle, HRFlowable,
            )
            from reportlab.lib.units import cm

            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                leftMargin=2 * cm,
                rightMargin=2 * cm,
                topMargin=2 * cm,
                bottomMargin=2 * cm,
            )

            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                "Title",
                parent=styles["Title"],
                fontSize=18,
                textColor=colors.HexColor("#003366"),
                spaceAfter=12,
            )
            heading_style = ParagraphStyle(
                "Heading",
                parent=styles["Heading2"],
                fontSize=13,
                textColor=colors.HexColor("#004499"),
                spaceAfter=6,
            )
            body_style = styles["BodyText"]
            body_style.fontSize = 10

            story = []

            # Title
            story.append(Paragraph(
                "Intelligent Network Topology and Routing Simulator",
                title_style,
            ))
            story.append(Paragraph(
                f"Report generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
                body_style,
            ))
            story.append(HRFlowable(width="100%", thickness=1,
                                    color=colors.HexColor("#004499")))
            story.append(Spacer(1, 0.4 * cm))

            # Topology summary
            if topology_summary:
                story.append(Paragraph("Network Topology Summary", heading_style))
                story.append(Paragraph(topology_summary, body_style))
                story.append(Spacer(1, 0.3 * cm))

            # Packet statistics
            if packet_stats:
                story.append(Paragraph("Packet Transmission Statistics", heading_style))
                stats_data = [
                    ["Metric", "Value"],
                    ["Total Packets", str(packet_stats.get("total", 0))],
                    ["Delivered", str(packet_stats.get("success", 0))],
                    ["Failed", str(packet_stats.get("failed", 0))],
                    ["Success Rate", f"{packet_stats.get('success_rate', 0)}%"],
                    ["Avg Route Cost", str(packet_stats.get("avg_cost", 0))],
                    ["Avg Hops", str(packet_stats.get("avg_hops", 0))],
                    ["Simulated Latency (ms)", str(packet_stats.get("simulated_latency_ms", 0))],
                ]
                tbl = Table(stats_data, colWidths=[8 * cm, 6 * cm])
                tbl.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#004499")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTSIZE", (0, 0), (-1, -1), 10),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                     [colors.HexColor("#EEF4FF"), colors.white]),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#004499")),
                ]))
                story.append(tbl)
                story.append(Spacer(1, 0.4 * cm))

            # Event log
            df = self.get_history_df()
            if not df.empty:
                story.append(Paragraph("Simulation Event Log", heading_style))
                table_data = [["Timestamp", "Type", "Summary"]]
                for _, row in df.iterrows():
                    table_data.append([
                        str(row.get("timestamp", "")),
                        str(row.get("type_label", "")),
                        str(row.get("summary", ""))[:80],
                    ])
                tbl2 = Table(
                    table_data,
                    colWidths=[4 * cm, 4 * cm, 9 * cm],
                    repeatRows=1,
                )
                tbl2.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#004499")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1),
                     [colors.HexColor("#EEF4FF"), colors.white]),
                    ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
                    ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#004499")),
                ]))
                story.append(tbl2)

            story.append(Spacer(1, 0.5 * cm))
            story.append(Paragraph(
                "⚠️ Note: Latency and utilization metrics are simulated estimates "
                "and do not reflect real physical network measurements.",
                body_style,
            ))

            doc.build(story)
            return buffer.getvalue()

        except ImportError:
            # Fallback: return a plain-text PDF warning
            fallback = (
                b"%PDF-1.0\n1 0 obj<</Type /Catalog /Pages 2 0 R>>endobj "
                b"2 0 obj<</Type /Pages /Kids [3 0 R] /Count 1>>endobj "
                b"3 0 obj<</Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                b"/Contents 4 0 R>>endobj "
                b"4 0 obj<</Length 44>>stream\n"
                b"BT /F1 12 Tf 72 720 Td (reportlab not installed) Tj ET\n"
                b"endstream endobj\n"
                b"xref\n0 5\n0000000000 65535 f \n"
                b"trailer<</Size 5 /Root 1 0 R>>\nstartxref\n0\n%%EOF"
            )
            return fallback
