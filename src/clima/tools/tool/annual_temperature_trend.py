from datetime import date
from typing import Any

from sqlalchemy import extract, func, select

from clima.db.schemas.weather_data import WeatherRecord
from clima.db.session import AsyncSessionLocal
from clima.tools.decorators import tool


@tool
async def analyze_annual_temperature_trend(
    start_date: date,
    end_date: date,
) -> dict[str, Any]:
    """
    Analyze annual mean temperature and tropical-day counts
    for each calendar year in the requested period.
    A tropical day is defined as a daily mean temperature >= 30°C.
    """

    if start_date > end_date:
        raise ValueError("start_date must be before or equal to end_date")

    year = extract("year", WeatherRecord.day)

    statement = (
        select(
            year.label("year"),
            func.avg(WeatherRecord.temperature_mean_d).label("mean_temperature"),
            func.count(WeatherRecord.day)
            .filter(WeatherRecord.temperature_mean_d.is_not(None))
            .label("temperature_records"),
            func.count(WeatherRecord.day)
            .filter(WeatherRecord.temperature_mean_d >= 30)
            .label("tropical_days"),
            func.count(WeatherRecord.day).label("total_days"),
        )
        .where(
            WeatherRecord.day >= start_date,
            WeatherRecord.day <= end_date,
        )
        .group_by(year)
        .order_by(year)
    )

    async with AsyncSessionLocal() as session:
        rows = (await session.execute(statement)).all()

    annual_results = [
        {
            "year": int(row.year),
            "mean_temperature": (
                round(float(row.mean_temperature), 2)
                if row.mean_temperature is not None
                else None
            ),
            "tropical_days": int(row.tropical_days),
            "temperature_records": int(row.temperature_records),
            "total_days": int(row.total_days),
        }
        for row in rows
    ]

    return {
        "status": "ok" if annual_results else "no_data",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "tropical_day_definition": "Daily mean temperature >= 30°C",
        "years_returned": len(annual_results),
        "annual_results": annual_results,
    }
