
from datetime import datetime, date
from decimal import Decimal
from pydantic import BaseModel, Field, ConfigDict, field_validator
from backend.forecast import STRATEGIES


def validate_money(value):
    amount = Decimal(str(value))

    if amount != amount.quantize(Decimal("0.01")):
        raise ValueError("Leidžiami tik 2 skaitmenys po kablelio")

    return value


class ExpenseCreate(BaseModel):
    model_config = ConfigDict(
        allow_inf_nan=False,
        str_strip_whitespace=True
    )

    client_id: int = Field(gt=0)
    amount: float = Field(ge=0.01, le=1_000_000_000)
    category: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=500)
    spent_on: datetime

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, value):
        return validate_money(value)

    @field_validator("spent_on")
    @classmethod
    def validate_date(cls, value):
        if value.date() > date.today():
            raise ValueError("Išlaidos data negali būti ateityje")
        return value


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class ClientSettings(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)

    budget: float = Field(ge=0.01, le=1_000_000_000)
    forecast_method: str
    sensitivity: float = Field(ge=1, le=6)

    @field_validator("budget")
    @classmethod
    def validate_budget(cls, value):
        return validate_money(value)

    @field_validator("forecast_method")
    @classmethod
    def validate_method(cls, value):
        if value != "auto" and value not in STRATEGIES:
            raise ValueError("Nežinomas prognozavimo metodas")
        return value
