import time
from pathlib import Path
from app.schemas.research import AgentEvent, SourceEvidence


def create_report(
    run_id: str,
    query: str,
    answer: str,
    sources: list[SourceEvidence],
    workflow: list[AgentEvent],
    confidence: int,
) -> Path:
    report_path = Path(settings_report_dir()) / f"{run_id}.md"
    report_path.write_text(answer, encoding="utf-8")
    
    pdf_path = Path(settings_report_dir()) / f"{run_id}.pdf"
    try:
        create_pdf_report(pdf_path, answer)
    except Exception as exc:
        print(f"Error generating PDF report: {exc}")
        
    return report_path


def settings_report_dir() -> Path:
    from app.core.config import settings
    return settings.report_dir


def create_pdf_report(pdf_path: Path, answer: str) -> None:
    from fpdf import FPDF
    
    class PDFReport(FPDF):
        def header(self):
            self.set_font("helvetica", "B", 8)
            self.set_text_color(156, 163, 175)
            self.cell(0, 10, "ResearchIQ - Multi-Agent Research Platform", border=0, align="L")
            self.cell(0, 10, time.strftime("%Y-%m-%d"), border=0, align="R", new_x="LMARGIN", new_y="NEXT")
            self.set_draw_color(229, 231, 235)
            self.line(10, 18, 200, 18)
            self.ln(10)

        def footer(self):
            self.set_y(-15)
            self.set_font("helvetica", "I", 8)
            self.set_text_color(156, 163, 175)
            self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")

    pdf = PDFReport()
    pdf.alias_nb_pages()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_font("helvetica", size=10)
    
    lines = answer.split("\n")
    in_table = False
    col_widths = [15, 45, 30, 20, 80]
    
    for line in lines:
        line = line.strip()
        if not line:
            if not in_table:
                pdf.ln(4)
            continue
            
        if line.startswith("# "):
            in_table = False
            pdf.ln(5)
            pdf.set_font("helvetica", "B", 16)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(0, 10, line[2:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
        elif line.startswith("## "):
            in_table = False
            pdf.ln(4)
            pdf.set_font("helvetica", "B", 13)
            pdf.set_text_color(2, 132, 199)
            pdf.cell(0, 8, line[3:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        elif line.startswith("### "):
            in_table = False
            pdf.ln(3)
            pdf.set_font("helvetica", "B", 11)
            pdf.set_text_color(71, 85, 105)
            pdf.cell(0, 6, line[4:].strip(), new_x="LMARGIN", new_y="NEXT")
            pdf.ln(2)
        elif line.startswith("- ") or line.startswith("* "):
            in_table = False
            pdf.set_font("helvetica", "", 10)
            pdf.set_text_color(51, 65, 85)
            pdf.set_x(15)
            pdf.cell(5, 6, "-", border=0)
            pdf.multi_cell(0, 6, line[2:].strip())
        elif line.startswith("|") and line.endswith("|"):
            if "---" in line:
                in_table = True
                continue
            cells = [c.strip() for c in line.split("|")[1:-1]]
            
            pdf.set_font("helvetica", "B" if not in_table else "", 8)
            pdf.set_text_color(15, 23, 42)
            
            for idx, cell in enumerate(cells):
                w = col_widths[min(idx, len(col_widths)-1)]
                pdf.cell(w, 6, cell[:min(len(cell), 45)], border=1)
            pdf.ln(6)
            in_table = True
        else:
            in_table = False
            pdf.set_font("helvetica", "", 10)
            pdf.set_text_color(51, 65, 85)
            pdf.multi_cell(0, 6, line)
            
    pdf.output(str(pdf_path))


