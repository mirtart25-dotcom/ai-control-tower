"""SCENARIO ENGINE — сценарное моделирование."""
from typing import Dict, List


def project_roe(ros: float, tat: float, em: float) -> float:
    """Прогноз ROE через DuPont."""
    return round(ros / 100 * tat * em * 100, 2)


def run_scenarios() -> Dict[str, List]:
    """3 сценария на 2027/2030 (Таблицы 46-50)."""
    years = [2025, 2027, 2030]
    scenarios = {
        "Базовый":       {"ros": [13.95, 11.0, 11.0], "tat": [1.37, 1.3, 1.3], "em": [2.84, 2.05, 1.38]},
        "Оптимистичный": {"ros": [13.95, 15.0, 15.0], "tat": [1.37, 1.5, 1.5], "em": [2.84, 1.85, 1.25]},
        "Пессимистичный":{"ros": [13.95, 6.0, 7.0],   "tat": [1.37, 1.1, 1.1], "em": [2.84, 2.53, 1.83]},
    }
    result = {"years": years}
    for name, p in scenarios.items():
        result[name] = [project_roe(p["ros"][i], p["tat"][i], p["em"][i])
                        for i in range(len(years))]
    return result


def sensitivity_matrix(tat: float = 1.37) -> Dict:
    """Матрица чувствительности ROE к ROS и EM (Таблица 52)."""
    ros_range = [9, 10, 11, 12, 13]
    em_range = [1.0, 1.5, 2.0, 2.5, 3.0]
    matrix = []
    for ros in ros_range:
        row = [round(ros / 100 * tat * em * 100, 2) for em in em_range]
        matrix.append(row)
    return {"ros": ros_range, "em": em_range, "matrix": matrix}
