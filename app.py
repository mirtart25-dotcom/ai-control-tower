"""AI Control Tower (Башня) — финансовый дашборд MVP."""
import streamlit as st
import plotly.graph_objects as go
import pandas as pd

from data.companies import COMPANIES, COMPANY_NAMES
GLANIT = COMPANIES["АО ГЛАНИТ"]
from data.peers import PEERS_2025
from core.calc_engine import calc_all, chain_substitution, golden_rule_check
from core.benchmark import calc_peers_roe, gap_analysis
from core.scenario import run_scenarios, sensitivity_matrix
from core.insights import generate_insights

# ---------- НАСТРОЙКА СТРАНИЦЫ ----------
# ---------- НАСТРОЙКА СТРАНИЦЫ ----------
st.set_page_config(
    page_title="AI Control Tower",
    layout="wide",
)

from auth import check_password

if not check_password():
    st.stop()   # дальше код не выполняется, пока пароль не верный

# Кастомный CSS для "вау-эффекта"
st.markdown("""
<style>
/* Светлые карточки метрик */
[data-testid="stMetric"] {
    background-color: #f0f4f8;
    border: 1px solid #d0d7de;
    border-radius: 12px;
    padding: 16px;
    box-shadow: 0 2px 6px rgba(0,0,0,0.08);
}
[data-testid="stMetric"] label,
[data-testid="stMetricValue"],
[data-testid="stMetricDelta"] {
    color: #1a1a2e !important;
}
</style>
""", unsafe_allow_html=True)

PLOTLY_THEME = "plotly_dark"
ACCENT = "#00d4ff"
ACCENT2 = "#5b8def"

st.title("🗼 AI Control Tower")
st.caption("Башня · Анализ эффективности капитала · АО ГЛАНИТ · MVP v0.1")

# ---------- РАСЧЁТЫ ----------
from data.companies import COMPANIES, COMPANY_NAMES

selected = st.selectbox("🏢 Выберите компанию", COMPANY_NAMES, index=0)
DATA = COMPANIES[selected]

results = calc_all(DATA)
df = pd.DataFrame([r.model_dump() for r in results])
last = results[-1].model_dump()

# флаг: есть ли EBIT (значит можно считать ROCE/ICR/спред)
HAS_EBIT = any(e is not None for e in DATA["ebit"])
if not HAS_EBIT:
    st.info("ℹ️ Для этой компании нет данных ОФР (EBIT). "
            "ROCE, ICR и спред показаны как «Н/Д». Источник: Приложение 1.")

# ---------- ВКЛАДКИ ----------
tab1, tab2, tab3, tab4 = st.tabs(
    ["📊 Профиль компании", "🏆 Бенчмарк", "🔮 Сценарии", "💡 Инсайты"]
)

# ============ TAB 1: ПРОФИЛЬ ============
with tab1:
    st.subheader("Ключевые показатели 2025")
    # Хелпер: значение или "Н/Д"
    def fmt(val, suffix="", plus=False):
        if val is None:
            return "Н/Д"
        sign = "+" if (plus and val >= 0) else ""
        return f"{sign}{val}{suffix}"

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("ROE", fmt(last['roe'], "%"))
    c2.metric("ROCE", fmt(last['roce'], "%"))
    c3.metric("Спред ROE–ROCE", fmt(last['spread'], " п.п.", plus=True))
    c4.metric("ICR", fmt(last['icr']))

    # График ROE / ROCE
    st.subheader("Динамика ROE и ROCE")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["year"], y=df["roe"], name="ROE",
                             line=dict(color=ACCENT, width=3), mode="lines+markers"))
    fig.add_trace(go.Scatter(x=df["year"], y=df["roce"], name="ROCE",
                             line=dict(color=ACCENT2, width=3), mode="lines+markers"))
    fig.add_trace(go.Bar(x=df["year"], y=df["spread"], name="Спред",
                         marker_color="rgba(0,212,255,0.25)"))
    fig.update_layout(template=PLOTLY_THEME, height=420,
                      hovermode="x unified", yaxis_title="%")
    st.plotly_chart(fig, use_container_width=True)

    # DuPont Waterfall 2024→2025
    st.subheader("DuPont Waterfall: что двигало ROE в 2025")
    cs = chain_substitution(
        {"ros": results[-2].ros, "tat": results[-2].tat, "em": results[-2].em},
        {"ros": last["ros"], "tat": last["tat"], "em": last["em"]},
    )
    wf = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["ROE 2024", "ROS", "TAT", "EM (рычаг)", "ROE 2025"],
        y=[cs["roe_base"], cs["impact_ros"], cs["impact_tat"],
           cs["impact_em"], cs["roe_report"]],
        connector={"line": {"color": "#555"}},
        increasing={"marker": {"color": "#00d4ff"}},
        decreasing={"marker": {"color": "#ff5b7f"}},
        totals={"marker": {"color": "#5b8def"}},
    ))
    wf.update_layout(template=PLOTLY_THEME, height=420, yaxis_title="ROE, %")
    st.plotly_chart(wf, use_container_width=True)

    # Золотое правило
    gr = golden_rule_check(GLANIT, len(GLANIT["years"]) - 1)
    if gr["valid"]:
        st.success(f"✅ Золотое правило выполнено: Тчп {gr['t_ni']}% > "
                   f"Тв {gr['t_rev']}% > Та {gr['t_assets']}% > 100%")
    else:
        st.warning("⚠️ Золотое правило нарушено")

# ============ TAB 2: БЕНЧМАРК ============
with tab2:
    st.subheader("ROE конкурентов (2025)")
    peers_roe = calc_peers_roe(PEERS_2025)
    pr_df = pd.DataFrame(peers_roe)
    colors = [ACCENT if n == "АО ГЛАНИТ" else "#444" for n in pr_df["name"]]
    bar = go.Figure(go.Bar(x=pr_df["roe"], y=pr_df["name"], orientation="h",
                           marker_color=colors, text=pr_df["roe"],
                           texttemplate="%{text}%"))
    bar.update_layout(template=PLOTLY_THEME, height=300, xaxis_title="ROE, %")
    st.plotly_chart(bar, use_container_width=True)

    col_a, col_b = st.columns(2)

    with col_a:
        st.subheader("Доли рынка 2025")
        ms = pd.DataFrame(MARKET_SHARE_2025)
        pie = go.Figure(go.Pie(labels=ms["name"], values=ms["share"], hole=0.45,
                               marker=dict(colors=["#00d4ff", "#5b8def", "#7b6cf6",
                                                   "#a05bf6", "#f65bb8", "#333"])))
        pie.update_layout(template=PLOTLY_THEME, height=380)
        st.plotly_chart(pie, use_container_width=True)

    with col_b:
        st.subheader("Radar: ГЛАНИТ vs конкуренты (2024)")
        radar = go.Figure()
        cats = ["Gross Margin", "EBITDA Margin", "Net Margin"]
        for p in PEERS_MARGINS_2024:
            radar.add_trace(go.Scatterpolar(
                r=[p["gross_margin"], p["ebitda_margin"], p["net_margin"]],
                theta=cats, fill="toself", name=p["name"]))
        radar.update_layout(template=PLOTLY_THEME, height=380,
                            polar=dict(radialaxis=dict(visible=True)))
        st.plotly_chart(radar, use_container_width=True)

    # Gap-анализ
    st.subheader("Gap-анализ: ГЛАНИТ vs Красное Эхо (2024)")
    glanit_m = PEERS_MARGINS_2024[0]
    echo_m = PEERS_MARGINS_2024[3]
    gaps = gap_analysis(glanit_m, echo_m,
                        ["gross_margin", "ebitda_margin", "net_margin"])
    st.dataframe(pd.DataFrame(gaps), use_container_width=True, hide_index=True)

# ============ TAB 3: СЦЕНАРИИ ============
with tab3:
    st.subheader("Прогноз ROE по сценариям")
    sc = run_scenarios()
    fig_sc = go.Figure()
    colors_sc = {"Базовый": ACCENT2, "Оптимистичный": "#00d4ff",
                 "Пессимистичный": "#ff5b7f"}
    for name in ["Базовый", "Оптимистичный", "Пессимистичный"]:
        fig_sc.add_trace(go.Scatter(x=sc["years"], y=sc[name], name=name,
                                    line=dict(color=colors_sc[name], width=3),
                                    mode="lines+markers"))
    # Факт 2025
    fig_sc.add_trace(go.Scatter(x=[2025], y=[54.27], name="ФАКТ 2025",
                                mode="markers", marker=dict(size=16, color="#ffd700",
                                                            symbol="star")))
    fig_sc.update_layout(template=PLOTLY_THEME, height=420, yaxis_title="ROE, %")
    st.plotly_chart(fig_sc, use_container_width=True)
    st.info("⭐ Факт 2025 (54,27%) превзошёл даже оптимистичный сценарий — "
            "благодаря быстрому рефинансированию и росту ROS до 13,95%")

    # Heatmap чувствительности
    st.subheader("Матрица чувствительности ROE (ROS × EM)")
    sm = sensitivity_matrix()
    heat = go.Figure(go.Heatmap(
        z=sm["matrix"], x=[f"EM={e}" for e in sm["em"]],
        y=[f"ROS={r}%" for r in sm["ros"]],
        colorscale="Viridis", text=sm["matrix"],
        texttemplate="%{text}%", showscale=True))
    heat.update_layout(template=PLOTLY_THEME, height=420)
    st.plotly_chart(heat, use_container_width=True)

# ============ TAB 4: ИНСАЙТЫ ============
with tab4:
    st.subheader("Автоматические выводы (rule-based)")
    insights = generate_insights(last)
    for ins in insights:
        if ins["level"] == "🔴":
            st.error(f"{ins['level']} {ins['text']}")
        elif ins["level"] == "🟡":
            st.warning(f"{ins['level']} {ins['text']}")
        else:
            st.success(f"{ins['level']} {ins['text']}")

    st.divider()
    st.subheader("Полная таблица показателей")
    show_df = df[["year", "roe", "roce", "ros", "tat", "em", "spread", "icr"]].copy()
    show_df = show_df.where(pd.notnull(show_df), "Н/Д")  # пустые → Н/Д
    st.dataframe(show_df, use_container_width=True, hide_index=True)
# ---------- ЭКСПОРТ ДЛЯ ИНВЕСТОРА (в сайдбаре) ----------
from core.report import build_pdf, build_excel

with st.sidebar:
    st.header("📤 Защищённый отчёт")
    pdf_pwd = st.text_input("Пароль для PDF", type="password", value="")

    if st.button("📄 Сформировать защищённый PDF", use_container_width=True):
        if not pdf_pwd:
            st.warning("Введите пароль для защиты PDF")
        else:
            from core.report import build_pdf, encrypt_pdf
            peers_roe = calc_peers_roe(PEERS_2025)
            insights = generate_insights(last)
            # ... собираем графики fig_dyn, fig_wf как раньше ...
            raw = build_pdf(df, last, insights, peers_roe, fig_dyn, fig_wf)
            protected = encrypt_pdf(raw, pdf_pwd)
            st.download_button(
                "⬇️ Скачать защищённый PDF",
                data=protected,
                file_name=f"{selected}_Report.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
            st.success("Готово! Сообщите инвестору пароль отдельным каналом.")
    # Пересобираем графики для PDF (те же, что на вкладках)
    fig_dyn = go.Figure()
    fig_dyn.add_trace(go.Scatter(x=df["year"], y=df["roe"], name="ROE",
                                 line=dict(color="#00d4ff", width=3)))
    fig_dyn.add_trace(go.Scatter(x=df["year"], y=df["roce"], name="ROCE",
                                 line=dict(color="#5b8def", width=3)))

    cs = chain_substitution(
        {"ros": results[-2].ros, "tat": results[-2].tat, "em": results[-2].em},
        {"ros": last["ros"], "tat": last["tat"], "em": last["em"]},
    )
    fig_wf = go.Figure(go.Waterfall(
        orientation="v",
        measure=["absolute", "relative", "relative", "relative", "total"],
        x=["ROE 2024", "ROS", "TAT", "EM", "ROE 2025"],
        y=[cs["roe_base"], cs["impact_ros"], cs["impact_tat"],
           cs["impact_em"], cs["roe_report"]],
    ))

    if st.button("📄 Сформировать PDF", use_container_width=True):
        with st.spinner("Генерация PDF..."):
            pdf_bytes = build_pdf(df, last, insights, peers_roe, fig_dyn, fig_wf)
            st.download_button(
                "⬇️ Скачать PDF-отчёт",
                data=pdf_bytes,
                file_name=f"GLANIT_Report_{pd.Timestamp.now():%Y%m%d}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

    if st.button("📊 Сформировать Excel", use_container_width=True):
        excel_bytes = build_excel(df, peers_roe, scenarios)
        st.download_button(
            "⬇️ Скачать Excel",
            data=excel_bytes,
            file_name=f"GLANIT_Data_{pd.Timestamp.now():%Y%m%d}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
