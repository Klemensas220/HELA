from abc import ABC, abstractmethod
from statistics import mean
from importlib import import_module
from pkgutil import iter_modules
from backend import forecast_plugins


class ForecastStrategy(ABC):

    @abstractmethod
    def predict(self, values):
        """Grąžina kito mėnesio prognozę."""
        pass


class MovingAverage(ForecastStrategy):

    def predict(self, values):
        return mean(values)
##aritmetinis

class WeightedAverage(ForecastStrategy):

    def predict(self, values):
        return sum(
            v * w
            for v, w in zip(values, (0.2, 0.3, 0.5))
        )
##svertinis mean sumALL kart zip svoris
## tiesine regresija salyga y=a+bx
class LinearRegression(ForecastStrategy):

    def predict(self, values):

        x = list(range(len(values)))
        x_avg, y_avg = mean(x), mean(values)

        b = sum(
            (i - x_avg) * (y - y_avg)
            for i, y in zip(x, values)
        )
##vardiklis (0-1)^2+(1-1)^2+(2-1)^2=2
        b /= sum(
            (i - x_avg) ** 2 for i in x
        )

        a = y_avg - b * x_avg

        return max(0, a + b * len(values))


STRATEGIES = {}
LABELS = {}


def register_method(name, label, strategy):

    if name == "auto" or name in STRATEGIES:
        raise ValueError(f"Metodas jau registruotas: {name}")

    if not isinstance(strategy, ForecastStrategy):
        raise TypeError("Reikalinga ForecastStrategy strategija")

    STRATEGIES[name] = strategy
    LABELS[name] = label


register_method(
    "moving_average",
    "Paprastas 3 mėnesių vidurkis",
    MovingAverage()
)

register_method(
    "weighted_average",
    "Svertinis 3 mėnesių vidurkis",
    WeightedAverage()
)

register_method(
    "linear_regression",
    "Tiesinė regresija",
    LinearRegression()
)


def load_plugins():

    for module in sorted(
        iter_modules(forecast_plugins.__path__),
        key=lambda m: m.name
    ):

        if not module.ispkg and not module.name.startswith("_"):
            import_module(
                f"backend.forecast_plugins.{module.name}"
            )


def available_methods():

    return [
        {
            "id": name,
            "label": LABELS[name]
        }
        for name in STRATEGIES
    ] + [
        {
            "id": "auto",
            "label": "Automatinis pasirinkimas"
        }
    ]


def backtest(values):

    return {
        name: mean(
            abs(strategy.predict(values[i-3:i]) - values[i])
            for i in range(3, len(values))
        )
        for name, strategy in STRATEGIES.items()
    } if len(values) >= 6 else {}


load_plugins()
