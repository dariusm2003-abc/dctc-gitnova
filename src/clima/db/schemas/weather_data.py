from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float
from sqlalchemy.orm import Mapped, mapped_column

from clima.db.base import Base


class WeatherRecord(Base):
    __tablename__ = "weather_records_daily"

    day: Mapped[date] = mapped_column(Date, primary_key=True)
    temperature_mean_d: Mapped[float | None] = mapped_column(Float, nullable=True)
    relative_humidity_mean_d: Mapped[float | None] = mapped_column(Float, nullable=True)
    dew_point_mean_d: Mapped[float | None] = mapped_column(Float, nullable=True)
    rain_sum_d: Mapped[float | None] = mapped_column(Float, nullable=True)


class WeatherRecordHourly(Base):
    __tablename__ = "weather_records_hourly"

    hour: Mapped[datetime] = mapped_column(DateTime, primary_key=True)
    temperature_hourly: Mapped[float | None] = mapped_column(Float, nullable=True)
    relative_humidity_hourly: Mapped[float | None] = mapped_column(Float, nullable=True)
    dew_point_hourly: Mapped[float | None] = mapped_column(Float, nullable=True)
    rain_hourly: Mapped[float | None] = mapped_column(Float, nullable=True)
