"""Ledger liveness and dependency readiness checks."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text


class DependencyHealth:
    def __init__(self, engine, keys):
        self._engine = engine
        self._keys = keys

    def database_ready(self):
        try:
            with self._engine.connect() as connection:
                with connection.begin():
                    connection.execute(
                        text("SET TRANSACTION READ ONLY")
                    )

                    result = connection.execute(
                        text("SELECT 1")
                    ).scalar_one()

                    return result == 1

        except Exception:
            return False

    def verification_ready(self):
        try:
            return bool(self._keys.ready())

        except Exception:
            return False

    def ready(self):
        database = self.database_ready()
        verification = self.verification_ready()

        return database and verification


def build_health_router(health):
    router = APIRouter(prefix="/health")

    @router.get("/live", include_in_schema=False)
    def live():
        return JSONResponse(
            {"status": "live"},
            headers={"Cache-Control": "no-store"},
        )

    @router.get("/ready", include_in_schema=False)
    def ready():
        available = health.ready()

        return JSONResponse(
            {
                "status": (
                    "ready" if available else "not_ready"
                ),
            },
            status_code=200 if available else 503,
            headers={"Cache-Control": "no-store"},
        )

    return router
