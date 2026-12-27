import asyncio
import logging
from collections.abc import Callable
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from clima.db.schemas.weather_data import WeatherRecord, WeatherRecordHourly
from clima.db.session import AsyncSessionLocal, async_engine
from clima.tools.schemas.get_weather_output import HourlyWeatherOutput, WeatherOutput
from clima.tools.tool.get_weather import get_weather_daily, get_weather_hourly

logger = logging.getLogger(__name__)

INITIAL_DATE = date(1990, 1, 1)
REFRESH_DAYS = 7
MAX_CHUNK_DAYS = 365
UPSERT_BATCH_SIZE = 1000
LOCAL_TIMEZONE = ZoneInfo("Europe/Bucharest")
WeatherFetcher = Callable[[date, date], WeatherOutput]
HourlyWeatherFetcher = Callable[[date, date], HourlyWeatherOutput]


def _date_chunks(start: date, end: date) -> list[tuple[date, date]]:
    chunks = []
    while start <= end:
        chunk_end = min(start + timedelta(days=MAX_CHUNK_DAYS - 1), end)
        chunks.append((start, chunk_end))
        start = chunk_end + timedelta(days=1)
    return chunks


async def extract_daily_weather(
    session: AsyncSession,
    *,
    today: date,
    fetch_daily: WeatherFetcher = get_weather_daily,
    backfill: bool = False,
) -> int:
    latest_day = await session.scalar(select(func.max(WeatherRecord.day)))
    yesterday = today - timedelta(days=1)

    start_day = INITIAL_DATE
    if latest_day is not None and not backfill:
        start_day = max(
            INITIAL_DATE,
            latest_day - timedelta(days=REFRESH_DAYS - 1),
        )

    if start_day > yesterday:
        logger.info("Daily weather data is already current through %s", yesterday)
        return 0

    total_records = 0
    for chunk_start, chunk_end in _date_chunks(start_day, yesterday):
        logger.info("Fetching daily weather: %s -> %s", chunk_start, chunk_end)
        weather = await asyncio.to_thread(fetch_daily, chunk_start, chunk_end)
        records = [
            {
                "day": day,
                "temperature_mean_d": temperature,
                "relative_humidity_mean_d": relative_humidity,
                "dew_point_mean_d": dew_point,
                "rain_sum_d": rain,
            }
            for day, temperature, relative_humidity, dew_point, rain in zip(
                weather.time,
                weather.temperature,
                weather.relative_humidity,
                weather.dew_point,
                weather.rain,
                strict=True,
            )
        ]
        if not records:
            continue

        for i in range(0, len(records), UPSERT_BATCH_SIZE):
            batch = records[i : i + UPSERT_BATCH_SIZE]
            statement = insert(WeatherRecord).values(batch)
            statement = statement.on_conflict_do_update(
                index_elements=[WeatherRecord.day],
                set_={
                    "temperature_mean_d": func.coalesce(
                        statement.excluded.temperature_mean_d,
                        WeatherRecord.temperature_mean_d,
                    ),
                    "relative_humidity_mean_d": func.coalesce(
                        statement.excluded.relative_humidity_mean_d,
                        WeatherRecord.relative_humidity_mean_d,
                    ),
                    "dew_point_mean_d": func.coalesce(
                        statement.excluded.dew_point_mean_d,
                        WeatherRecord.dew_point_mean_d,
                    ),
                    "rain_sum_d": func.coalesce(
                        statement.excluded.rain_sum_d,
                        WeatherRecord.rain_sum_d,
                    ),
                },
            )
            await session.execute(statement)

        await session.commit()
        total_records += len(records)

    logger.info("Inserted or refreshed %d daily weather records", total_records)
    return total_records


async def extract_hourly_weather(
    session: AsyncSession,
    *,
    today: date,
    fetch_hourly: HourlyWeatherFetcher = get_weather_hourly,
    backfill: bool = False,
) -> int:
    latest_hour = await session.scalar(select(func.max(WeatherRecordHourly.hour)))
    yesterday = today - timedelta(days=1)

    start_day = INITIAL_DATE
    if latest_hour is not None and not backfill:
        start_day = max(
            INITIAL_DATE,
            latest_hour.date() - timedelta(days=REFRESH_DAYS - 1),
        )

    if start_day > yesterday:
        logger.info("Hourly weather data is already current through %s", yesterday)
        return 0

    total_records = 0
    for chunk_start, chunk_end in _date_chunks(start_day, yesterday):
        logger.info("Fetching hourly weather: %s -> %s", chunk_start, chunk_end)
        weather = await asyncio.to_thread(fetch_hourly, chunk_start, chunk_end)
        records = [
            {
                "hour": hour,
                "temperature_hourly": temperature,
                "relative_humidity_hourly": relative_humidity,
                "dew_point_hourly": dew_point,
                "rain_hourly": rain,
            }
            for hour, temperature, relative_humidity, dew_point, rain in zip(
                weather.time,
                weather.temperature,
                weather.relative_humidity,
                weather.dew_point,
                weather.rain,
                strict=True,
            )
        ]
        if not records:
            continue

        for i in range(0, len(records), UPSERT_BATCH_SIZE):
            batch = records[i : i + UPSERT_BATCH_SIZE]
            statement = insert(WeatherRecordHourly).values(batch)
            statement = statement.on_conflict_do_update(
                index_elements=[WeatherRecordHourly.hour],
                set_={
                    "temperature_hourly": func.coalesce(
                        statement.excluded.temperature_hourly,
                        WeatherRecordHourly.temperature_hourly,
                    ),
                    "relative_humidity_hourly": func.coalesce(
                        statement.excluded.relative_humidity_hourly,
                        WeatherRecordHourly.relative_humidity_hourly,
                    ),
                    "dew_point_hourly": func.coalesce(
                        statement.excluded.dew_point_hourly,
                        WeatherRecordHourly.dew_point_hourly,
                    ),
                    "rain_hourly": func.coalesce(
                        statement.excluded.rain_hourly,
                        WeatherRecordHourly.rain_hourly,
                    ),
                },
            )
            await session.execute(statement)

        await session.commit()
        total_records += len(records)

    logger.info("Inserted or refreshed %d hourly weather records", total_records)
    return total_records


async def _run_extraction() -> int:
    try:
        today = datetime.now(LOCAL_TIMEZONE).date()
        async with AsyncSessionLocal() as session:
            daily_count = await extract_daily_weather(session, today=today)
            hourly_count = await extract_hourly_weather(session, today=today)
            return daily_count + hourly_count
    finally:
        await async_engine.dispose()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    inserted = asyncio.run(_run_extraction())

    print(f"Extraction completed. Processed {inserted} records.")
