"""
CALC ENGINE — финансовый движок.
Эталоны для тестов: ROE 2025 = 54,27%, ROCE 2025 = 40,67%.
"""
from typing import Dict, List, Optional
from core.models import CalcResult

TAX_RATE = 0.20  # ставка налога на прибыль РФ


def _avg(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None:
        return None
    return (a + b) / 2


def calc_capital_employed(equity: float, interest_debt: float) -> float:
    """CE = СК + весь процентный долг (формула 12а, скорр. методология)."""
    return equity + interest_debt


def calc_year(data: Dict, idx: int) -> CalcResult:
    """Расчёт всех мультипликаторов за год по индексу idx."""
    year = data["years"][idx]
    res = CalcResult(year=year)

    rev = data["revenue"][idx]
    ni = data["net_income"][idx]
    assets = data["assets"][idx]
    eq_end = data["equity"][idx]
    ebit = data["ebit"][idx]
    int_debt = data["interest_debt"][idx]
    int_paid = data["interest_paid"][idx]
    lt = data["lt_liab"][idx]
    st = data["st_liab"][idx]

    # Средние значения (берём предыдущий год, если есть)
    eq_start = data["equity"][idx - 1] if idx > 0 else eq_end
    assets_start = data["assets"][idx - 1] if idx > 0 else assets
    avg_eq = _avg(eq_start, eq_end)
    avg_assets = _avg(assets_start, assets)

    # ROE = ЧП / средний СК (формула 5)
    if avg_eq and avg_eq != 0:
        res.roe = round(ni / avg_eq * 100, 2)

    # ROS = ЧП / Выручка
    if rev:
        res.ros = round(ni / rev * 100, 2)

    # TAT = Выручка / средние активы
    if avg_assets:
        res.tat = round(rev / avg_assets, 2)

    # EM = средние активы / средний СК
    if avg_eq:
        res.em = round(avg_assets / avg_eq, 2)

    # ROA = ЧП / средние активы
    if avg_assets:
        res.roa = round(ni / avg_assets * 100, 2)

    # ROCE = EBIT / средний CE (формула 12, скорр. методология)
    ce_end = calc_capital_employed(eq_end, int_debt)
    res.capital_employed = ce_end
    if ebit is not None and idx > 0:
        ce_start = calc_capital_employed(
            data["equity"][idx - 1], data["interest_debt"][idx - 1]
        )
        avg_ce = _avg(ce_start, ce_end)
        if avg_ce:
            res.roce = round(ebit / avg_ce * 100, 2)

    # Спред ROE - ROCE (Таблица 35)
    if res.roe is not None and res.roce is not None:
        res.spread = round(res.roe - res.roce, 2)

    # ICR = EBIT / проценты к уплате (Таблица 21)
    if ebit is not None and int_paid:
        res.icr = round(ebit / int_paid, 2)

    # D/E по процентному долгу
    if eq_end:
        res.debt_to_equity = round(int_debt / eq_end, 2)

    return res


def calc_all(data: Dict) -> List[CalcResult]:
    """Расчёт по всем годам."""
    return [calc_year(data, i) for i in range(len(data["years"]))]


def dupont_3factor(ros: float, tat: float, em: float) -> float:
    """3-факторная модель DuPont: ROE = ROS × TAT × EM (формула 16)."""
    return round(ros / 100 * tat * em * 100, 2)


def chain_substitution(base: Dict, report: Dict) -> Dict:
    """
    Метод цепных подстановок для ROE (Таблицы 31-32).
    base/report: {'ros':%, 'tat':, 'em':}
    """
    r0 = base["ros"] / 100 * base["tat"] * base["em"] * 100
    r1 = report["ros"] / 100 * base["tat"] * base["em"] * 100  # подстановка ROS
    r2 = report["ros"] / 100 * report["tat"] * base["em"] * 100  # + TAT
    r3 = report["ros"] / 100 * report["tat"] * report["em"] * 100  # + EM

    return {
        "roe_base": round(r0, 2),
        "roe_report": round(r3, 2),
        "impact_ros": round(r1 - r0, 2),
        "impact_tat": round(r2 - r1, 2),
        "impact_em": round(r3 - r2, 2),
        "total": round(r3 - r0, 2),
    }


def golden_rule_check(data: Dict, idx: int) -> Dict:
    """Золотое правило: Тчп > Тв > Та > 100% (Таблица П4.5)."""
    if idx == 0:
        return {"valid": None}
    t_ni = data["net_income"][idx] / data["net_income"][idx - 1] * 100 \
        if data["net_income"][idx - 1] != 0 else None
    t_rev = data["revenue"][idx] / data["revenue"][idx - 1] * 100
    t_assets = data["assets"][idx] / data["assets"][idx - 1] * 100
    valid = (t_ni and t_ni > t_rev > t_assets > 100)
    return {
        "t_ni": round(t_ni, 1) if t_ni else None,
        "t_rev": round(t_rev, 1),
        "t_assets": round(t_assets, 1),
        "valid": valid,
    }
