
from collections import defaultdict
from datetime import date
from decimal import Decimal
from statistics import mean, median
from backend.forecast import STRATEGIES, LABELS, backtest


def money(value):
    return float(round(Decimal(str(value)), 2))


def monthly_totals(expenses):
    monthly = defaultdict(Decimal)

    for expense in expenses:
        month = str(expense["spent_on"])[:7]
        monthly[month] += Decimal(str(expense["amount"]))

    return {m: money(v) for m, v in sorted(monthly.items())}


def analyze_expense(expenses):
    by_category = defaultdict(Decimal)

    for expense in expenses:
        category = expense["category"]
        by_category[category] += Decimal(str(expense["amount"]))

    return {
        "total": money(sum(by_category.values())),
        "by_category": {k: money(v) for k, v in by_category.items()},
        "top_category": max(by_category, key=by_category.get, default=None),
        "monthly": monthly_totals(expenses)
    }


def month_number(month):
    year, m = map(int, month.split("-"))
    return year * 12 + m - 1
#tikrinimas ar menesei eina iseiles pasikeitus metams

def forecast_expenses(expenses, method="moving_average", as_of=None):
    if method not in STRATEGIES and method != "auto":
        raise ValueError("Nežinomas prognozavimo metodas")

    today = as_of or date.today()
    current_month = today.strftime("%Y-%m")

    completed = [
        e for e in expenses
        if str(e["spent_on"])[:7] < current_month
    ]

    monthly = monthly_totals(completed)
    months = list(monthly)

    if len(months) < 3:
        return {
            "forecast": None,
            "message": "Prognozei reikia bent 3 mėnesių duomenų"
        }

    start = len(months) - 1

    while start > 0 and month_number(months[start]) - month_number(months[start - 1]) == 1:
        start -= 1

    months = months[start:]

    if len(months) < 3:
        return {
            "forecast": None,
            "message": "Reikia 3 iš eilės einančių mėnesių duomenų"
        }

    values = [monthly[m] for m in months]
    scores = backtest(values)
    selected = method

    if method == "auto":
        selected = min(scores, key=scores.get) if scores else "moving_average"

    prediction = max(0, STRATEGIES[selected].predict(values[-3:]))
    year, m = divmod(month_number(months[-1]) + 1, 12)
    forecast_month = f"{year:04d}-{m + 1:02d}"

    warning = ""
    if forecast_month < current_month:
        warning = "Išlaidų istorija pasenusi. Pridėkite naujesnių duomenų."

    return {
        "forecast": money(prediction),
        "based_on_months": months[-3:],
        "forecast_month": forecast_month,
        "method": LABELS[selected],
        "selected_method": selected,
        "requested_method": method,
        "mae": {k: money(v) for k, v in scores.items()},
        "backtest_count": len(values) - 3 if scores else 0,
        "warning": warning
    }


def detect_anomalies(expenses, sensitivity=3.0):
    anomalies = []
    history = []

    for month, amount in monthly_totals(expenses).items():
        if len(history) >= 2:
            baseline = median(history)
            mad = median(abs(v - baseline) for v in history)
            spread = max(1.4826 * mad, baseline * 0.2, 1.0)
            threshold = baseline + sensitivity * spread

            if amount > threshold:
                anomalies.append({
                    "month": month,
                    "amount": money(amount),
                    "average": money(mean(history)),
                    "median": money(baseline),
                    "mad": money(mad),
                    "threshold": money(threshold),
                    "message": "Neįprastai didelės išlaidos"
                })

        history.append(amount)
        history = history[-6:]

    return anomalies


def analyze_budget(expenses, budget, method="moving_average", as_of=None):
    budget = money(budget)

    if budget <= 0:
        raise ValueError("Biudžetas turi būti teigiamas")

    forecast = forecast_expenses(expenses, method, as_of)
    predicted = forecast["forecast"]

    result = {
        "budget": budget,
        "forecast": predicted,
        "forecast_month": forecast.get("forecast_month"),
        "remaining": None,
        "overspending": None,
        "usage_percent": None,
        "status": "insufficient_data",
        "message": forecast.get("message", ""),
        "warning": forecast.get("warning", "")
    }

    if predicted is None:
        return result

    remaining = money(budget - predicted)

    if remaining < 0:
        status = "over_budget"
        message = "Prognozuojamas biudžeto viršijimas"
    elif remaining == 0:
        status = "at_limit"
        message = "Prognozuojamas visas biudžeto panaudojimas"
    else:
        status = "within_budget"
        message = "Prognozė neviršija biudžeto"

    result.update({
        "remaining": remaining,
        "overspending": max(0, -remaining),
        "usage_percent": money(predicted / budget * 100),
        "status": status,
        "message": message
    })

    return result
