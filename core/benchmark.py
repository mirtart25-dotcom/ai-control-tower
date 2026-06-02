"""BENCHMARKING — сравнительный анализ."""
from typing import List, Dict
import statistics


def calc_peers_roe(peers: List[Dict]) -> List[Dict]:
    """ROE конкурентов через средний СК (Таблица 37)."""
    result = []
    for p in peers:
        avg_eq = (p["equity_start"] + p["equity_end"]) / 2
        roe = round(p["net_income"] / avg_eq * 100, 2)
        result.append({"name": p["name"], "roe": roe})
    return sorted(result, key=lambda x: x["roe"], reverse=True)


def industry_stats(values: List[float], drop_outliers: bool = True) -> Dict:
    """Средние/медиана с отсечением выбросов >100% (как в Приложении 3)."""
    clean = [v for v in values if v is not None]
    if drop_outliers:
        clean = [v for v in clean if abs(v) <= 100]
    if not clean:
        return {}
    return {
        "mean": round(statistics.mean(clean), 2),
        "median": round(statistics.median(clean), 2),
        "min": round(min(clean), 2),
        "max": round(max(clean), 2),
    }


def gap_analysis(target: Dict, best: Dict, metrics: List[str]) -> List[Dict]:
    """Gap-анализ target vs best-in-class (Таблица 38)."""
    gaps = []
    for m in metrics:
        if m in target and m in best:
            gap = round(target[m] - best[m], 2)
            gaps.append({
                "metric": m,
                "target": target[m],
                "best": best[m],
                "gap": gap,
                "status": "🔴 отставание" if gap < 0 else "🟢 опережение",
            })
    return gaps


def best_in_class(peers: List[Dict], metric: str) -> Dict:
    """Поиск лидера по показателю."""
    valid = [p for p in peers if metric in p]
    if not valid:
        return {}
    return max(valid, key=lambda x: x[metric])
