from datetime import date

from pydantic import BaseModel


class TemperatureOutput(BaseModel):
    answer: str
    start_date: date
    end_date: date
    tools_used: list[str]


class DaysOutput(TemperatureOutput):
    pass
