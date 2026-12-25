import threading
import time
from datetime import date
from typing import Any

import httpx

from clima.tools.decorators import tool
from clima.tools.schemas.get_weather_output import HourlyWeatherOutput, WeatherOutput

ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"
REQUEST_TIMEOUT = httpx.Timeout(120.0, connect=60.0)
MAX_RETRIES = 4
RETRY_STATUS_CODES = {429, 500, 502, 503, 504}

_thread_local = threading.local()


def _get_client() -> httpx.Client:
    client = getattr(_thread_local, "client", None)
    if client is None or client.is_closed:
        client = httpx.Client(timeout=REQUEST_TIMEOUT)
        _thread_local.client = client
    return client


def _reset_client() -> None:
    client = getattr(_thread_local, "client", None)
    if client is not None and not client.is_closed:
        client.close()
    _thread_local.client = None


def _fetch_open_meteo(
    params: dict[str, str | int | float | bool | list[Any] | None],
) -> dict[str, Any]:
    for attempt in range(MAX_RETRIES):
        try:
            response = _get_client().get(url=ARCHIVE_API_URL, params=params)
            if response.status_code in RETRY_STATUS_CODES and attempt < MAX_RETRIES - 1:
                retry_after = response.headers.get("Retry-After")
                delay = (
                    float(retry_after)
                    if retry_after and retry_after.isdigit()
                    else 2.0**attempt
                )
                time.sleep(delay)
                continue
            response.raise_for_status()
            return response.json()
        except (httpx.TimeoutException, httpx.TransportError):
            _reset_client()
            if attempt == MAX_RETRIES - 1:
                raise
            time.sleep(2.0**attempt)

    raise RuntimeError("Unreachable retry loop termination")


@tool
def get_weather_hourly(start_date: date, end_date: date) -> HourlyWeatherOutput:
    """Fetch hourly temperature, relative humidity, dew point, and rainfall."""

    params: dict[str, str | int | float | bool | list[Any] | None] = {
        "latitude": 47.6573,
        "longitude": 23.5681,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "hourly": [
            "temperature_2m",
            "relative_humidity_2m",
            "dew_point_2m",
            "rain",
        ],
        "timezone": "Europe/Bucharest",
    }

    data = _fetch_open_meteo(params)

    hourly = data["hourly"]
    return HourlyWeatherOutput(
        location="Baia Mare",
        start_date=start_date,
        end_date=end_date,
        temperature=hourly["temperature_2m"],
        relative_humidity=hourly["relative_humidity_2m"],
        dew_point=hourly["dew_point_2m"],
        rain=hourly["rain"],
        time=hourly["time"],
    )


@tool
def get_weather_daily(start_date: date, end_date: date) -> WeatherOutput:
    """Fetch daily mean temperature, humidity, dew point, and rainfall sum."""

    params: dict[str, str | int | float | bool | list[Any] | None] = {
        "latitude": 47.6573,
        "longitude": 23.5681,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": [
            "temperature_2m_mean",
            "relative_humidity_2m_mean",
            "dew_point_2m_mean",
            "rain_sum",
        ],
        "timezone": "Europe/Bucharest",
    }

    data = _fetch_open_meteo(params)

    daily = data["daily"]
    return WeatherOutput(
        location="Baia Mare",
        start_date=start_date,
        end_date=end_date,
        temperature=daily["temperature_2m_mean"],
        relative_humidity=daily["relative_humidity_2m_mean"],
        dew_point=daily["dew_point_2m_mean"],
        rain=daily["rain_sum"],
        time=daily["time"],
    )
