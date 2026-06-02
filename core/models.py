"""Модели данных с валидацией на входе."""
from pydantic import BaseModel, field_validator
from typing import Optional


class YearFinancials(BaseModel):
    year: int
    revenue: float
    net_income: float
    assets: float
    equity: float
    lt_liab: float
    st_liab: float
    ebit: Optional[float] = None
    interest_debt: float = 0.0
    interest_paid: Optional[float] = None

    @field_validator("assets", "revenue")
    @classmethod
    def positive_check(cls, v, info):
        if v < 0:
            raise ValueError(f"{info.field_name} не может быть отрицательным")
        return v


class CalcResult(BaseModel):
    """Результаты расчётов за год."""
    year: int
    roe: Optional[float] = None
    roce: Optional[float] = None
    roa: Optional[float] = None
    ros: Optional[float] = None
    tat: Optional[float] = None
    em: Optional[float] = None
    capital_employed: Optional[float] = None
    spread: Optional[float] = None       # ROE - ROCE
    icr: Optional[float] = None
    debt_to_equity: Optional[float] = None
