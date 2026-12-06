from statistics import median
from backend.forecast import ForecastStrategy, register_method


class MedianForecast(ForecastStrategy):

    def predict(self, values):
        return median(values)


register_method(
    "median",
    "3 mėnesių mediana",
    MedianForecast()
)
