from typing import Any
from uuid import UUID

from pydantic import BaseModel


class ProxyRequest(BaseModel):
    operationType: str
    payload: dict[str, Any] = {}


class ResponseMeta(BaseModel):
    requestId: UUID
    operation: str
    upstreamStatus: int
    latencyMs: int


class ProxyResponse(BaseModel):
    data: list[Any]
    meta: ResponseMeta
