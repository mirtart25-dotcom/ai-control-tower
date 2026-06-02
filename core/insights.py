"""INSIGHTS — автоматические триггеры (без LLM в MVP)."""
from typing import List, Dict

def generate_insights(result: Dict) -> List[Dict]:
    """Rule-based триггеры из последнего года."""
    insights = []
    eq = result.get("equity")
    if eq is not None and eq < 0:
        insights.append({"level": "🔴",
        "text": "Отрицательный собственный капитал — ROE не интерпретируется"})
        de = result.get("debt_to_equity")
    if de and de > 2.0:
        insights.append({"level": "🔴", "text": f"Высокая долговая нагрузка (D/E = {de})"})
    elif de and de <= 1.2:
        insights.append({"level": "🟢", "text": f"Сбалансированная структура долга (D/E = {de})"})

    icr = result.get("icr")
    if icr and icr < 3.0:
        insights.append({"level": "🔴", "text": f"Риск обслуживания долга (ICR = {icr} < 3.0)"})
    elif icr and icr >= 5.0:
        insights.append({"level": "🟢", "text": f"Комфортное покрытие процентов (ICR = {icr})"})
    elif icr:
        insights.append({"level": "🟡", "text": f"ICR = {icr}: ниже целевого 5.0"})

    em = result.get("em")
    if em and em > 3.0:
        insights.append({"level": "🟡", "text": f"Агрессивный леверидж (EM = {em})"})

    spread = result.get("spread")
    if spread is not None and spread > 0:
        insights.append({"level": "🟢", "text": f"Положительный эффект фин. рычага (спред +{spread} п.п.)"})
    elif spread is not None and spread < 0:
        insights.append({"level": "🔴", "text": f"Отрицательный эффект рычага (спред {spread} п.п.)"})

    return insights
