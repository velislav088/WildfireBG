# SPDX-License-Identifier: GPL-3.0-or-later
import json
import logging
import sys
from collections.abc import Awaitable, Callable
from typing import Annotated

import psycopg
from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.responses import Response

from .engine import Engine, SubprocessEngine
from .limits import BodyLimitMiddleware, RequestRateLimitMiddleware, client_address, rate_key
from .models import (
    ARRIVAL_TIME_FILE,
    ClusterStats,
    DomainError,
    ErrorCode,
    ErrorResponse,
    Health,
    LandscapesResponse,
    RunMetadata,
    RunRequest,
    RunResult,
    Submission,
    WorkersResponse,
)
from .queue import Queue
from .service import Service
from .settings import Settings


def create_app(
    settings: Settings | None = None, *, queue: Queue | None = None, engine: Engine | None = None
) -> FastAPI:
    settings = settings or Settings()
    logging.basicConfig(stream=sys.stdout, level=logging.INFO, format="%(message)s")
    service = Service(
        settings,
        queue or Queue(settings.database_url),
        engine
        or SubprocessEngine(
            settings.engine_bin,
            settings.engine_config,
            settings.engine_timeout_s,
            device=settings.engine_device,
        ),
    )
    errors = {status: {"model": ErrorResponse} for status in (404, 409, 422, 429, 503)}
    app = FastAPI(title="WildfireBG", version="0.1.0", responses=errors)
    app.state.service = service
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_request_body_bytes)
    # Added after the body limit, so it runs first; CORS, added next, wraps its 429 answers.
    app.add_middleware(
        RequestRateLimitMiddleware,
        per_minute=settings.request_limit_per_minute,
        trusted_proxies=settings.trusted_proxies,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["content-type", "idempotency-key"],
        expose_headers=["Retry-After"],
    )

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError) -> JSONResponse:
        retry_after = exc.retry_after
        if retry_after is None and exc.status == 429:
            retry_after = 3600  # the rolling hour of the submission limit (docs/api.md)
        return JSONResponse(
            status_code=exc.status,
            content=ErrorResponse(error=exc.error).model_dump(mode="json"),
            headers={"Retry-After": str(retry_after)} if retry_after is not None else None,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        limited = any(
            (
                e["type"] == "less_than_equal"
                and e["loc"][-1] in ("ensemble_size", "max_steps", "horizon_min", "speed_ms")
            )
            or (e["type"] == "too_long" and e["loc"][-1] == "horizons_min")
            for e in exc.errors()
        )
        return await domain_error(
            request,
            DomainError(ErrorCode.limit_exceeded if limited else ErrorCode.invalid_request, 422),
        )

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return await domain_error(
            request,
            DomainError(
                ErrorCode.run_not_found if exc.status_code == 404 else ErrorCode.invalid_request,
                exc.status_code,
            ),
        )

    @app.exception_handler(psycopg.Error)
    @app.exception_handler(OSError)
    async def unavailable(request: Request, exc: Exception) -> JSONResponse:
        return await domain_error(request, DomainError(ErrorCode.service_unavailable, 503))

    @app.middleware("http")
    async def request_log(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        response = await call_next(request)
        logging.getLogger(__name__).info(
            json.dumps(
                {"event": "http_request", "method": request.method, "status": response.status_code}
            )
        )
        return response

    @app.get("/v1/health", response_model=Health)
    def health() -> Health:
        return service.health()

    @app.get("/v1/landscapes", response_model=LandscapesResponse)
    def landscapes() -> LandscapesResponse:
        return LandscapesResponse(items=service.landscape_infos())

    @app.get("/v1/workers", response_model=WorkersResponse)
    def workers() -> WorkersResponse:
        return service.workers()

    @app.get("/v1/stats", response_model=ClusterStats)
    def stats() -> ClusterStats:
        return service.stats()

    @app.post("/v1/runs", response_model=Submission, status_code=202)
    def submit(
        body: RunRequest,
        request: Request,
        idempotency_keys: Annotated[list[str] | None, Header(alias="Idempotency-Key")] = None,
    ) -> Submission:
        if idempotency_keys is not None and len(idempotency_keys) != 1:
            raise DomainError(ErrorCode.invalid_request, 422, "Use one idempotency key header")
        return service.submit(
            body,
            rate_key(client_address(request, settings.trusted_proxies)),
            idempotency_keys[0] if idempotency_keys is not None else None,
        )

    @app.get("/v1/runs/{id}", response_model=RunMetadata, response_model_exclude_unset=True)
    def run(id: str) -> RunMetadata:
        return service.metadata(id)

    @app.get("/v1/runs/{id}/result", response_model=RunResult, response_model_exclude_unset=True)
    def result(id: str) -> RunResult:
        return service.result(id)

    @app.get(
        "/v1/runs/{id}/burn_probability.tif",
        response_class=Response,
        responses={200: {"content": {"image/tiff": {}}}},
    )
    def probability(id: str) -> Response:
        return Response(content=service.file(id, "burn_probability.tif"), media_type="image/tiff")

    @app.get(
        "/v1/runs/{id}/arrival_time.tif",
        response_class=Response,
        responses={200: {"content": {"image/tiff": {}}}},
    )
    def arrival_time(id: str) -> Response:
        return Response(
            content=service.optional_file(id, ARRIVAL_TIME_FILE), media_type="image/tiff"
        )

    @app.get(
        "/v1/runs/{id}/outputs/burn_probability_{minutes}min.tif",
        response_class=Response,
        responses={200: {"content": {"image/tiff": {}}}},
    )
    def horizon(id: str, minutes: str) -> Response:
        return Response(content=service.horizon(id, minutes), media_type="image/tiff")

    @app.get(
        "/v1/runs/{id}/manifest",
        response_class=Response,
        responses={200: {"content": {"application/json": {}}}},
    )
    def manifest(id: str) -> Response:
        return Response(
            content=service.file(id, "run_manifest.json"), media_type="application/json"
        )

    return app


app = create_app()
