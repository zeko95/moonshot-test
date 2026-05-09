import time
import uuid

from fastapi import APIRouter, HTTPException, Request

from src.entrypoints.proxy_api.DTOs.proxy_dto import (
    ProxyRequest,
    ProxyResponse,
    ResponseMeta,
)
from src.service import mapper
from src.service.handlers import OPERATION_HANDLERS

router = APIRouter()


@router.post("/execute", response_model=ProxyResponse)
def execute(request: Request, body: ProxyRequest) -> ProxyResponse:
    start = time.monotonic()
    request_id = uuid.UUID(request.state.request_id)

    request.state.operation_type = body.operationType

    cmd = mapper.map_request(body.operationType, body.payload)

    handler = OPERATION_HANDLERS[body.operationType]
    adapter = request.app.state.adapter

    try:
        data = handler(cmd, adapter)
        upstream_status = 200
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream error")

    latency_ms = int((time.monotonic() - start) * 1000)

    return ProxyResponse(
        data=data,
        meta=ResponseMeta(
            requestId=request_id,
            operation=body.operationType,
            upstreamStatus=upstream_status,
            latencyMs=latency_ms,
        ),
    )
