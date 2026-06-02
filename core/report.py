"""REPORTING — генерация PDF и Excel отчётов для инвестора."""
import io
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
)
from pypdf import PdfReader, PdfWriter
import io

def encrypt_pdf(pdf_bytes: bytes, password: str) -> bytes:
    """Шифрует PDF паролем (AES-256)."""
    reader = PdfReader(io.BytesIO(pdf_bytes))
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(user_password=password, algorithm="AES-256")
    out = io.BytesIO()
    writer.write(out)
    out.seek(0)
    return out.getvalue()
ACCENT = "#00d4ff"


# ---------- ВСПОМОГАТЕЛЬНОЕ: рендер графика в PNG ----------
def _fig_to_png(fig: go.Figure, width: int = 700, height: int = 380) -> io.BytesIO:
    """Plotly Figure → PNG в память (через kaleido)."""
    fig.update_layout(template="plotly_white")  # светлая тема для печати
    img_bytes = fig.to_image(format="png", width=width, height=height, scale=2)
    return io.BytesIO(img_bytes)


# ---------- PDF ----------
def build_pdf(df: pd.DataFrame, last: dict, insights: list,
              peers_roe: list, fig_dynamics: go.Figure,
              fig_waterfall: go.Figure) -> bytes:
    """Сборка PDF-отчёта для инвестора."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=1.5 * cm, bottomMargin=1.5 * cm,
                            leftMargin=2 * cm, rightMargin=2 * cm)

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleX", parent=styles["Title"],
                                 textColor=colors.HexColor("#1a2b4a"), fontSize=22)
    h2 = ParagraphStyle("H2X", parent=styles["Heading2"],
                        textColor=colors.HexColor(ACCENT), fontSize=14)
    normal = styles["Normal"]

    story = []

    # Шапка
    story.append(Paragraph("AI Control Tower — Инвестиционный отчёт", title_style))
    story.append(Paragraph("АО «ГЛАНИТ» · Анализ эффективности капитала (ROE/ROCE)", normal))
    story.append(Paragraph(
        f"Сформировано: {datetime.now().strftime('%d.%m.%Y %H:%M')}", normal))
    story.append(Spacer(1, 0.6 * cm))

    # Ключевые показатели
    story.append(Paragraph("Ключевые показатели 2025", h2))
    kpi_data = [
        ["Показатель", "Значение", "Комментарий"],
        ["ROE", f"{last['roe']}%", "Лидер среди конкурентов"],
        ["ROCE", f"{last['roce']}%", "Создание стоимости (WACC 20,8-24,1%)"],
        ["Спред ROE-ROCE", f"+{last['spread']} п.п.", "Положительный фин. рычаг"],
        ["ICR", f"{last['icr']}", "Цель 5.0+ к 2027 г."],
        ["D/E (процентный)", f"{last['debt_to_equity']}", "Нормализован после рефинанс."],
    ]
    kpi_table = Table(kpi_data, colWidths=[5 * cm, 4 * cm, 7 * cm])
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a2b4a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#eef6fb")]),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 0.5 * cm))

    # График динамики
    story.append(Paragraph("Динамика ROE и ROCE (2018-2025)", h2))
    story.append(Image(_fig_to_png(fig_dynamics), width=16 * cm, height=8.5 * cm))
    story.append(Spacer(1, 0.4 * cm))

    # DuPont Waterfall
    story.append(Paragraph("Факторный анализ ROE (DuPont, 2024→2025)", h2))
    story.append(Image(_fig_to_png(fig_waterfall), width=16 * cm, height=8.5 * cm))
    story.append(Spacer(1, 0.4 * cm))

    # Бенчмарк
    story.append(Paragraph("Сравнение с конкурентами (ROE 2025)", h2))
    bench_data = [["Компания", "ROE, %"]] + \
                 [[p["name"], f"{p['roe']}"] for p in peers_roe]
    bench_table = Table(bench_data, colWidths=[10 * cm, 4 * cm])
    bench_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1a2b4a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    story.append(bench_table)
    story.append(Spacer(1, 0.5 * cm))

    # Инсайты
    story.append(Paragraph("Автоматические выводы", h2))
    for ins in insights:
        story.append(Paragraph(f"• {ins['text']}", normal))
    story.append(Spacer(1, 0.5 * cm))

    # Дисклеймер
    disclaimer = ParagraphStyle("Disc", parent=normal, fontSize=7,
                                textColor=colors.grey)
    story.append(Paragraph(
        "Отчёт сформирован автоматически системой AI Control Tower (MVP). "
        "Расчёты выполнены по данным РСБУ. Не является инвестиционной рекомендацией.",
        disclaimer))

    doc.build(story)
    buf.seek(0)
    return buf.getvalue()


# ---------- EXCEL ----------
def build_excel(df: pd.DataFrame, peers_roe: list,
                scenarios: dict) -> bytes:
    """Сборка Excel с расчётами."""
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        # Лист 1: показатели по годам
        df.to_excel(writer, sheet_name="Показатели", index=False)
        # Лист 2: бенчмарк
        pd.DataFrame(peers_roe).to_excel(writer, sheet_name="Бенчмарк", index=False)
        # Лист 3: сценарии
        sc_df = pd.DataFrame({
            "Год": scenarios["years"],
            "Базовый": scenarios["Базовый"],
            "Оптимистичный": scenarios["Оптимистичный"],
            "Пессимистичный": scenarios["Пессимистичный"],
        })
        sc_df.to_excel(writer, sheet_name="Сценарии", index=False)
    buf.seek(0)
    return buf.getvalue()
