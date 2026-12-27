from fastapi import APIRouter

from clima.api.schemas.health import HealthOutput

router = APIRouter(prefix="/healthz", tags=["Healthcheck"])


@router.get("")
def heathz() -> HealthOutput:
    return HealthOutput(status="ok", database="connected")
