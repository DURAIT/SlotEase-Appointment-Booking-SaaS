import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import Base, engine
from app.errors import APIError
from app.routers import appointments, auth, public, services, stats, working_hours

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
logger = logging.getLogger("slotease")


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    if get_settings().seed_on_startup:
        from app.seed import seed

        seed()
        logger.info("Demo data seeded")
    yield


app = FastAPI(
    title="SlotEase",
    version="1.0.0",
    summary="Multi-tenant appointment booking for clinics, salons and physio centres.",
    lifespan=lifespan,
)

settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(APIError)
def handle_api_error(_request: Request, exc: APIError) -> JSONResponse:
    return JSONResponse(status_code=exc.status, content={"code": exc.code, "message": exc.message})


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/")
def root() -> dict:
    return {"name": "SlotEase", "docs": "/docs", "health": "/health"}


app.include_router(auth.router)
app.include_router(public.router)
app.include_router(appointments.router)
app.include_router(services.router)
app.include_router(working_hours.router)
app.include_router(stats.router)
