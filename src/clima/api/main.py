from fastapi import FastAPI

from clima.api.routers import health

app = FastAPI(title="Ame - a weather agent that will help with Baia Mare's weather")

app.include_router(health.router)
