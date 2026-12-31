"""FastAPI application for facility location optimization."""

from fastapi import FastAPI

from api.routers.optimization import router as optimization_router


app = FastAPI(
    title="Facility Location Optimization API",
    description="QUBO-based facility location optimization service.",
    version="0.1.0",
)

app.include_router(optimization_router)


@app.get("/health")
def health() -> dict[str, str]:
    """Check whether the API is running."""

    return {"status": "online"}
