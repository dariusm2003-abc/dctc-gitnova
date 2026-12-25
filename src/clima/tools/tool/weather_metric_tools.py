from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, select

from clima.db.schemas.weather_data import WeatherRecord, WeatherRecordHourly
from clima.db.session import AsyncSessionLocal
from clima.tools.decorators import tool

LOCAL_TIMEZONE = ZoneInfo("Europe/Bucharest")
MAX_TOOL_ROWS = 2_000
DEFAULT_DAILY_LIMIT = 366
DEFAULT_HOURLY_LIMIT = 500

ToolResult = dict[str, Any]
AggregateFunction = Callable[[Any], Any]

def _validate_range(start: date | datetime, end: date | datetime) -> None:
    """Reject inverted date/time ranges before querying PostgreSQL."""
    if start > end:
        raise ValueError("start must be earlier than or equal to end")


def _validate_limit(limit: int) -> None:
    if not 1 <= limit <= MAX_TOOL_ROWS:
        raise ValueError(f"limit must be between 1 and {MAX_TOOL_ROWS}")


def _as_float(value: Any) -> float | None:
    return None if value is None else float(value)


def _to_database_local_time(value: datetime) -> datetime:
    """Convert aware datetimes to Bucharest wall time for TIMESTAMP columns.

    The hourly database column is TIMESTAMP WITHOUT TIME ZONE. A naive datetime
    is therefore interpreted as Europe/Bucharest local time. An aware datetime
    is converted to that timezone and then made naive for the SQL comparison.
    """
    if value.tzinfo is None:
        return value
    return value.astimezone(LOCAL_TIMEZONE).replace(tzinfo=None)


async def _daily_aggregate(
    *,
    metric: str,
    column: Any,
    aggregate: AggregateFunction,
    start_date: date,
    end_date: date,
    unit: str,
    operation: str,
) -> ToolResult:
    _validate_range(start_date, end_date)

    statement = (
        select(
            aggregate(column),
            func.count(column),
            func.count(WeatherRecord.day),
        )
        .where(
            WeatherRecord.day >= start_date,
            WeatherRecord.day <= end_date,
        )
    )

    async with AsyncSessionLocal() as session:
        value, records_with_data, records_in_range = (
            await session.execute(statement)
        ).one()

    numeric_value = _as_float(value)
    return {
        "status": "ok" if numeric_value is not None else "no_data",
        "metric": metric,
        "resolution": "daily",
        "operation": operation,
        "value": numeric_value,
        "unit": unit,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "records_with_data": int(records_with_data),
        "records_in_range": int(records_in_range),
    }


async def _hourly_aggregate(
    *,
    metric: str,
    column: Any,
    aggregate: AggregateFunction,
    start_time: datetime,
    end_time: datetime,
    unit: str,
    operation: str,
) -> ToolResult:
    start_time = _to_database_local_time(start_time)
    end_time = _to_database_local_time(end_time)
    _validate_range(start_time, end_time)

    statement = (
        select(
            aggregate(column),
            func.count(column),
            func.count(WeatherRecordHourly.hour),
        )
        .where(
            WeatherRecordHourly.hour >= start_time,
            WeatherRecordHourly.hour <= end_time,
        )
    )

    async with AsyncSessionLocal() as session:
        value, records_with_data, records_in_range = (
            await session.execute(statement)
        ).one()

    numeric_value = _as_float(value)
    return {
        "status": "ok" if numeric_value is not None else "no_data",
        "metric": metric,
        "resolution": "hourly",
        "operation": operation,
        "value": numeric_value,
        "unit": unit,
        "start_time": start_time.isoformat(sep=" "),
        "end_time": end_time.isoformat(sep=" "),
        "records_with_data": int(records_with_data),
        "records_in_range": int(records_in_range),
    }


@tool
async def mean_relative_humidity(
    start_date: date,
    end_date: date,
) -> ToolResult:
    """Return the average daily mean relative humidity (%) over an inclusive date range."""
    return await _daily_aggregate(
        metric="relative_humidity",
        column=WeatherRecord.relative_humidity_mean_d,
        aggregate=func.avg,
        start_date=start_date,
        end_date=end_date,
        unit="%",
        operation="average",
    )


@tool
async def mean_dew_point(
    start_date: date,
    end_date: date,
) -> ToolResult:
    """Return the average daily mean dew point (°C) over an inclusive date range."""
    return await _daily_aggregate(
        metric="dew_point",
        column=WeatherRecord.dew_point_mean_d,
        aggregate=func.avg,
        start_date=start_date,
        end_date=end_date,
        unit="°C",
        operation="average",
    )


@tool
async def total_rainfall(
    start_date: date,
    end_date: date,
) -> ToolResult:
    """Return total daily precipitation (mm) over an inclusive date range."""
    return await _daily_aggregate(
        metric="rainfall",
        column=WeatherRecord.rain_sum_d,
        aggregate=func.sum,
        start_date=start_date,
        end_date=end_date,
        unit="mm",
        operation="sum",
    )


@tool
async def mean_hourly_relative_humidity(
    start_time: datetime,
    end_time: datetime,
) -> ToolResult:
    """Return average hourly relative humidity (%) over an inclusive time range."""
    return await _hourly_aggregate(
        metric="relative_humidity",
        column=WeatherRecordHourly.relative_humidity_hourly,
        aggregate=func.avg,
        start_time=start_time,
        end_time=end_time,
        unit="%",
        operation="average",
    )


@tool
async def mean_hourly_dew_point(
    start_time: datetime,
    end_time: datetime,
) -> ToolResult:
    """Return average hourly dew point (°C) over an inclusive time range."""
    return await _hourly_aggregate(
        metric="dew_point",
        column=WeatherRecordHourly.dew_point_hourly,
        aggregate=func.avg,
        start_time=start_time,
        end_time=end_time,
        unit="°C",
        operation="average",
    )


@tool
async def total_hourly_rainfall(
    start_time: datetime,
    end_time: datetime,
) -> ToolResult:
    """Sum hourly precipitation values (mm) over an inclusive time range."""
    return await _hourly_aggregate(
        metric="rainfall",
        column=WeatherRecordHourly.rain_hourly,
        aggregate=func.sum,
        start_time=start_time,
        end_time=end_time,
        unit="mm",
        operation="sum",
    )


@tool
async def get_daily_weather_signals(
    start_date: date,
    end_date: date,
    limit: int = DEFAULT_DAILY_LIMIT,
) -> ToolResult:
    """Fetch daily humidity, dew point, and rainfall records; no temperature fields."""
    _validate_range(start_date, end_date)
    _validate_limit(limit)

    statement = (
        select(
            WeatherRecord.day,
            WeatherRecord.relative_humidity_mean_d,
            WeatherRecord.dew_point_mean_d,
            WeatherRecord.rain_sum_d,
        )
        .where(
            WeatherRecord.day >= start_date,
            WeatherRecord.day <= end_date,
        )
        .order_by(WeatherRecord.day.asc())
        .limit(limit + 1)
    )

    async with AsyncSessionLocal() as session:
        rows = (await session.execute(statement)).all()

    truncated = len(rows) > limit
    rows = rows[:limit]
    records = [
        {
            "date": day.isoformat(),
            "relative_humidity_mean": _as_float(humidity),
            "dew_point_mean": _as_float(dew_point),
            "rain_sum": _as_float(rain),
        }
        for day, humidity, dew_point, rain in rows
    ]

    return {
        "status": "ok" if records else "no_data",
        "resolution": "daily",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "records_returned": len(records),
        "truncated": truncated,
        "records": records,
        "units": {
            "relative_humidity_mean": "%",
            "dew_point_mean": "°C",
            "rain_sum": "mm",
        },
    }


@tool
async def get_hourly_weather_signals(
    start_time: datetime,
    end_time: datetime,
    limit: int = DEFAULT_HOURLY_LIMIT,
) -> ToolResult:
    """Fetch hourly humidity, dew point, and rainfall; no temperature fields.

    Times are inclusive. Naive datetimes are treated as Europe/Bucharest local
    time; aware datetimes are converted to Europe/Bucharest before querying.
    """
    start_time = _to_database_local_time(start_time)
    end_time = _to_database_local_time(end_time)
    _validate_range(start_time, end_time)
    _validate_limit(limit)

    statement = (
        select(
            WeatherRecordHourly.hour,
            WeatherRecordHourly.relative_humidity_hourly,
            WeatherRecordHourly.dew_point_hourly,
            WeatherRecordHourly.rain_hourly,
        )
        .where(
            WeatherRecordHourly.hour >= start_time,
            WeatherRecordHourly.hour <= end_time,
        )
        .order_by(WeatherRecordHourly.hour.asc())
        .limit(limit + 1)
    )

    async with AsyncSessionLocal() as session:
        rows = (await session.execute(statement)).all()

    truncated = len(rows) > limit
    rows = rows[:limit]
    records = [
        {
            "time": hour.isoformat(sep=" "),
            "relative_humidity": _as_float(humidity),
            "dew_point": _as_float(dew_point),
            "rain": _as_float(rain),
        }
        for hour, humidity, dew_point, rain in rows
    ]

    return {
        "status": "ok" if records else "no_data",
        "resolution": "hourly",
        "start_time": start_time.isoformat(sep=" "),
        "end_time": end_time.isoformat(sep=" "),
        "timezone": "Europe/Bucharest",
        "records_returned": len(records),
        "truncated": truncated,
        "records": records,
        "units": {
            "relative_humidity": "%",
            "dew_point": "°C",
            "rain": "mm",
        },
    }

WEATHER_SIGNAL_TOOLS = (
    mean_relative_humidity,
    mean_dew_point,
    total_rainfall,
    mean_hourly_relative_humidity,
    mean_hourly_dew_point,
    total_hourly_rainfall,
    get_daily_weather_signals,
    get_hourly_weather_signals,
)
