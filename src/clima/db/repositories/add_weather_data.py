import asyncio
from datetime import date

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from clima.db.schemas.weather_data import WeatherRecord
from clima.tools.tool.get_weather import get_weather_daily


async def insert_weather_record(
    session: AsyncSession,
    start_date: date,
    end_date: date,
) -> int:
    weather_data = await asyncio.to_thread(get_weather_daily, start_date, end_date)

    rows = [
        {
            "day": day,
            "temperature_mean_d": temperature,
            "relative_humidity_mean_d": relative_humidity,
            "dew_point_mean_d": dew_point,
            "rain_sum_d": rain,
        }
        for day, temperature, relative_humidity, dew_point, rain in zip(
            weather_data.time,
            weather_data.temperature,
            weather_data.relative_humidity,
            weather_data.dew_point,
            weather_data.rain,
            strict=True,
        )
    ]
    if not rows:
        return 0
    stmt = pg_insert(WeatherRecord).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=["day"],
        set_={
            "temperature_mean_d": stmt.excluded.temperature_mean_d,
            "relative_humidity_mean_d": stmt.excluded.relative_humidity_mean_d,
            "dew_point_mean_d": stmt.excluded.dew_point_mean_d,
            "rain_sum_d": stmt.excluded.rain_sum_d,
        },
    )

    try:
        await session.execute(stmt)
        await session.commit()
    except SQLAlchemyError:
        await session.rollback()
        print("The data couldn't be inserted to the database due to some problems.")
        raise

    return len(rows)
