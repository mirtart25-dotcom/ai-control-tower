"""Тесты на эталонных цифрах из диссертации."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from data.companies import COMPANIES
GLANIT = COMPANIES["АО ГЛАНИТ"]
from core.calc_engine import calc_all, dupont_3factor


def test_roe_2025():
    """ROE 2025 должен быть ≈ 54,27% (Таблица 26)."""
    results = calc_all(GLANIT)
    roe_2025 = results[-1].roe
    assert abs(roe_2025 - 54.27) < 0.5, f"ROE = {roe_2025}, ожидали 54.27"


def test_roce_2025():
    """ROCE 2025 должен быть ≈ 40,67% (Таблица 27)."""
    results = calc_all(GLANIT)
    roce_2025 = results[-1].roce
    assert abs(roce_2025 - 40.67) < 1.0, f"ROCE = {roce_2025}, ожидали 40.67"


def test_dupont_consistency():
    """DuPont должен сходиться с прямым ROE."""
    results = calc_all(GLANIT)
    r = results[-1]
    dupont = dupont_3factor(r.ros, r.tat, r.em)
    assert abs(dupont - r.roe) < 3.0  # допуск на округления
