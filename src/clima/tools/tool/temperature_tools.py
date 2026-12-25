from datetime import date, datetime, time, timedelta

from sqlalchemy import and_, func, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from clima.db.schemas.weather_data import WeatherRecord, WeatherRecordHourly
from clima.db.session import AsyncSessionLocal
from clima.tools.decorators import tool
from clima.tools.schemas.temperature_output import DaysOutput, TemperatureOutput


def make_temperature_tools(session_factory: async_sessionmaker[AsyncSession]):
    def _hourly_range(start_date: date, end_date: date):
        """Inclusive date filter for DateTime column: [start_date 00:00, next_day 00:00)."""
        start_dt = datetime.combine(start_date, time.min)
        end_dt = datetime.combine(end_date + timedelta(days=1), time.min)
        return and_(
            WeatherRecordHourly.hour >= start_dt,
            WeatherRecordHourly.hour < end_dt,
        )

    async def _run_scalar(stmt) -> float | None:
        async with session_factory() as session:
            result = await session.execute(stmt)
            value = result.scalar_one_or_none()
            return float(value) if value is not None else None

    async def _run_count(stmt) -> int:
        async with session_factory() as session:
            result = await session.execute(stmt)
            return result.scalar_one()

    def _output(
        value: float | None,
        start_date: date,
        end_date: date,
        tool_name: str,
        unit: str,
        output_type: type[TemperatureOutput] = TemperatureOutput,
    ) -> TemperatureOutput:
        answer = (
            f"{value} {unit}"
            if value is not None
            else "No data available for the requested date range."
        )
        return output_type(
            answer=answer,
            start_date=start_date,
            end_date=end_date,
            tools_used=[tool_name],
        )

    # --- Daily tools ---

    @tool
    async def mean_temperature(
        start_date: date, end_date: date
    ) -> TemperatureOutput:
        """Calculates the mean of daily mean temperatures from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(func.avg(WeatherRecord.temperature_mean_d)).where(
            WeatherRecord.day.between(start_date, end_date)
        )
        return _output(
            await _run_scalar(stmt),
            start_date,
            end_date,
            "mean_temperature",
            "°C",
        )

    @tool
    async def max_temperature(
        start_date: date, end_date: date
    ) -> TemperatureOutput:
        """Calculates the maximum daily mean temperature from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(func.max(WeatherRecord.temperature_mean_d)).where(
            WeatherRecord.day.between(start_date, end_date)
        )
        return _output(
            await _run_scalar(stmt),
            start_date,
            end_date,
            "max_temperature",
            "°C",
        )

    @tool
    async def min_temperature(
        start_date: date, end_date: date
    ) -> TemperatureOutput:
        """Calculates the minimum daily mean temperature from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(func.min(WeatherRecord.temperature_mean_d)).where(
            WeatherRecord.day.between(start_date, end_date)
        )
        return _output(
            await _run_scalar(stmt),
            start_date,
            end_date,
            "min_temperature",
            "°C",
        )

    @tool
    async def tropical_days(start_date: date, end_date: date) -> TemperatureOutput:
        """Counts days with daily mean temperature >= 30°C from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(
            func.count(WeatherRecord.day).filter(
                WeatherRecord.temperature_mean_d >= 30
            )
        ).where(WeatherRecord.day.between(start_date, end_date))
        return _output(
            await _run_count(stmt),
            start_date,
            end_date,
            "tropical_days",
            "days",
            DaysOutput,
        )

    @tool
    async def winter_days(start_date: date, end_date: date) -> TemperatureOutput:
        """Counts days with daily mean temperature <= 0°C from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(
            func.count(WeatherRecord.day).filter(
                WeatherRecord.temperature_mean_d <= 0
            )
        ).where(WeatherRecord.day.between(start_date, end_date))
        return _output(
            await _run_count(stmt),
            start_date,
            end_date,
            "winter_days",
            "days",
            DaysOutput,
        )

    @tool
    async def temperate_days(start_date: date, end_date: date) -> TemperatureOutput:
        """Counts days with 0°C < daily mean temperature < 30°C from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(
            func.count(WeatherRecord.day).filter(
                and_(
                    WeatherRecord.temperature_mean_d > 0,
                    WeatherRecord.temperature_mean_d < 30,
                )
            )
        ).where(WeatherRecord.day.between(start_date, end_date))
        return _output(
            await _run_count(stmt),
            start_date,
            end_date,
            "temperate_days",
            "days",
            DaysOutput,
        )

    # --- Hourly tools ---

    @tool
    async def mean_temperature_hourly(
        start_date: date, end_date: date
    ) -> TemperatureOutput:
        """Calculates the mean of hourly temperatures from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(func.avg(WeatherRecordHourly.temperature_hourly)).where(
            _hourly_range(start_date, end_date)
        )
        return _output(
            await _run_scalar(stmt),
            start_date,
            end_date,
            "mean_temperature_hourly",
            "°C",
        )

    @tool
    async def max_temperature_hourly(
        start_date: date, end_date: date
    ) -> TemperatureOutput:
        """Calculates the maximum hourly temperature from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(func.max(WeatherRecordHourly.temperature_hourly)).where(
            _hourly_range(start_date, end_date)
        )
        return _output(
            await _run_scalar(stmt),
            start_date,
            end_date,
            "max_temperature_hourly",
            "°C",
        )

    @tool
    async def min_temperature_hourly(
        start_date: date, end_date: date
    ) -> TemperatureOutput:
        """Calculates the minimum hourly temperature from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(func.min(WeatherRecordHourly.temperature_hourly)).where(
            _hourly_range(start_date, end_date)
        )
        return _output(
            await _run_scalar(stmt),
            start_date,
            end_date,
            "min_temperature_hourly",
            "°C",
        )

    @tool
    async def tropical_hours(start_date: date, end_date: date) -> TemperatureOutput:
        """Counts hours with hourly temperature >= 30°C from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(
            func.count(WeatherRecordHourly.hour).filter(
                WeatherRecordHourly.temperature_hourly >= 30
            )
        ).where(_hourly_range(start_date, end_date))
        return _output(
            await _run_count(stmt),
            start_date,
            end_date,
            "tropical_hours",
            "hours",
            DaysOutput,
        )

    @tool
    async def winter_hours(start_date: date, end_date: date) -> TemperatureOutput:
        """Counts hours with hourly temperature <= 0°C from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(
            func.count(WeatherRecordHourly.hour).filter(
                WeatherRecordHourly.temperature_hourly <= 0
            )
        ).where(_hourly_range(start_date, end_date))
        return _output(
            await _run_count(stmt),
            start_date,
            end_date,
            "winter_hours",
            "hours",
            DaysOutput,
        )

    @tool
    async def temperate_hours(start_date: date, end_date: date) -> TemperatureOutput:
        """Counts hours with 0°C < hourly temperature < 30°C from start_date to end_date (inclusive, YYYY-MM-DD)."""
        stmt = select(
            func.count(WeatherRecordHourly.hour).filter(
                and_(
                    WeatherRecordHourly.temperature_hourly > 0,
                    WeatherRecordHourly.temperature_hourly < 30,
                )
            )
        ).where(_hourly_range(start_date, end_date))
        return _output(
            await _run_count(stmt),
            start_date,
            end_date,
            "temperate_hours",
            "hours",
            DaysOutput,
        )

make_temperature_tools(AsyncSessionLocal)