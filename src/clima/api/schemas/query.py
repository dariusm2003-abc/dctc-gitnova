from datetime import date
from typing import Literal, TypeGuard, get_args

from pydantic import BaseModel

ToolName = Literal[
    "mean_temperature",
    "max_temperature",
    "min_temperature",
    "tropical_days",
    "winter_days",
    "temperate_days",
    "mean_temperature_hourly",
    "max_temperature_hourly",
    "min_temperature_hourly",
    "tropical_hours",
    "winter_hours",
    "temperate_hours",
    "mean_relative_humidity",
    "max_relative_humidity",
    "min_relative_humidity",
    "mean_relative_humidity_hourly",
    "max_relative_humidity_hourly",
    "min_relative_humidity_hourly",
    "mean_dew_point",
    "max_dew_point",
    "min_dew_point",
    "mean_dew_point_hourly",
    "max_dew_point_hourly",
    "min_dew_point_hourly",
    "mean_rain",
    "max_rain",
    "min_rain",
    "mean_rain_hourly",
    "max_rain_hourly",
    "min_rain_hourly",
    "get_weather_hourly",
    "get_weather_daily",
    "total_rainfall",
    "mean_hourly_relative_humidity",
    "mean_hourly_dew_point",
    "total_hourly_rainfall",
    "get_daily_weather_signals",
    "get_hourly_weather_signals",
    "analyze_annual_temperature_trend",
]

_VALID_TOOL_NAMES = frozenset(get_args(ToolName))


def _is_tool_name(name: str) -> TypeGuard[ToolName]:
    return name in _VALID_TOOL_NAMES


class HumanRequest(BaseModel):
    question: str


class AIResponse(BaseModel):
    answer: str | None
    start_date: date | None
    end_date: date | None
    tools_used: list[ToolName] | None
