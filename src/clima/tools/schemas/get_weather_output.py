from datetime import UTC, date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class _BaseWeatherOutput(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    location: Literal["Baia Mare"]
    start_date: date = Field(ge=date(1940, 1, 1))
    end_date: date = Field(ge=date(1940, 1, 1))
    temperature: list[float | None]
    relative_humidity: list[float | None] = Field(
        description="Relative humidity in percent."
    )
    dew_point: list[float | None] = Field(description="Dew point in degrees Celsius.")
    rain: list[float | None] = Field(description="Rainfall in millimeters.")

    @field_validator("start_date", "end_date")
    @classmethod
    def check_dates(cls, v: date) -> date:
        if v > datetime.now(UTC).date():
            raise ValueError("Date cannot be in the future (Not this time, bro)")
        return v


class WeatherOutput(_BaseWeatherOutput):
    time: list[date]

    @model_validator(mode="after")
    def check_consistency(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        series_lengths = {
            len(self.time),
            len(self.temperature),
            len(self.relative_humidity),
            len(self.dew_point),
            len(self.rain),
        }
        if len(series_lengths) != 1:
            raise ValueError("time and weather series must have equal length")
        return self


class HourlyWeatherOutput(_BaseWeatherOutput):
    time: list[datetime]

    @model_validator(mode="after")
    def check_consistency(self):
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        series_lengths = {
            len(self.time),
            len(self.temperature),
            len(self.relative_humidity),
            len(self.dew_point),
            len(self.rain),
        }
        if len(series_lengths) != 1:
            raise ValueError("time and weather series must have equal length")
        return self
