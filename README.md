# Moonshot

A FastAPI reverse proxy that routes `POST /proxy/execute` to the [OpenLiga API](https://api.openligadb.de) by `operationType`.

## Run

```bash
# Start with Docker
make up

# Local dev (requires direnv + poetry)
direnv allow
poetry install
poetry run uvicorn src.main:app --reload --port 8000
```

## Test

```bash
make test          # in Docker
poetry run pytest  # locally
```

## Endpoint

```
POST /proxy/execute
Content-Type: application/json
```

### Payload Schemas

| operationType    | Required payload fields                           |
|-----------------|---------------------------------------------------|
| `ListLeagues`   | _(none)_                                          |
| `GetLeagueMatches` | `leagueShortcut` (string), `season` (string) |
| `GetTeam`       | `teamId` (integer)                                |
| `GetMatch`      | `matchId` (integer)                               |

### Response Schema

```json
{
  "data": [ ... ],
  "meta": {
    "requestId": "uuid4",
    "operation": "GetLeagueMatches",
    "upstreamStatus": 200,
    "latencyMs": 142
  }
}
```

`data` is always a list. Single-object responses (`GetTeam`, `GetMatch`) are wrapped in a one-element list.

## Example Requests

**ListLeagues**
```bash
curl -X POST http://localhost:8000/proxy/execute \
  -H "Content-Type: application/json" \
  -d '{"operationType": "ListLeagues", "payload": {}}'
```

**GetLeagueMatches**
```bash
curl -X POST http://localhost:8000/proxy/execute \
  -H "Content-Type: application/json" \
  -d '{"operationType": "GetLeagueMatches", "payload": {"leagueShortcut": "bl1", "season": "2023"}}'
```

**GetTeam**
```bash
curl -X POST http://localhost:8000/proxy/execute \
  -H "Content-Type: application/json" \
  -d '{"operationType": "GetTeam", "payload": {"teamId": 7}}'
```

**GetMatch**
```bash
curl -X POST http://localhost:8000/proxy/execute \
  -H "Content-Type: application/json" \
  -d '{"operationType": "GetMatch", "payload": {"matchId": 42}}'
```

## Architecture

### Decision Mapper (`src/service/mapper.py`)

`map_request(operationType, payload)` is the single routing function:

1. Checks `operationType` against a registry of known operations — raises `400` immediately if unknown.
2. Validates required payload fields — raises `400` with the missing field name if any are absent.
3. Constructs and returns a typed frozen dataclass command (`ListLeaguesCmd`, `GetLeagueMatchesCmd`, etc.).

The endpoint then dispatches via `OPERATION_HANDLERS[operationType](cmd, adapter)`.

### Adapter Pattern (`src/adapters/sports/`)

`AbstractSportsProvider` defines four methods: `list_leagues`, `get_league_matches`, `get_team`, `get_match`. `OpenLigaAdapter` is the only implementation — it wraps `httpx.Client` calls with:

- A **concurrency rate limiter** (`threading.Semaphore`) — raises `429` if `RATE_LIMIT_CALLS` concurrent calls are already in-flight.
- **Exponential backoff with jitter** via `tenacity` — retries on `429` and `5xx` responses up to `RETRY_MAX_ATTEMPTS` times.

Swapping providers means implementing `AbstractSportsProvider` and passing the new instance to `create_app(adapter=...)` in `bootstrap.py`.

## Sample Structured Logs

```json
{"timestamp": "2026-05-09T12:00:00.123Z", "level": "INFO", "logger": "logging_middleware", "message": "Inbound request", "correlation_id": "a1b2c3", "method": "POST", "path": "/proxy/execute"}
{"timestamp": "2026-05-09T12:00:00.265Z", "level": "INFO", "logger": "logging_middleware", "message": "Outbound response", "correlation_id": "a1b2c3", "status_code": 200}
{"timestamp": "2026-05-09T12:00:00.266Z", "level": "INFO", "logger": "audit", "message": "Audit", "requestId": "uuid4", "correlationId": "a1b2c3", "operation": "GetLeagueMatches", "latencyMs": 142, "upstreamStatus": 200, "validationOutcome": "ok"}
```

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENLIGA_BASE_URL` | `https://api.openligadb.de` | Upstream base URL |
| `RATE_LIMIT_CALLS` | `10` | Max concurrent upstream calls |
| `RETRY_MAX_ATTEMPTS` | `3` | Max retry attempts on 429/5xx |
| `RETRY_BASE_DELAY` | `0.5` | Initial backoff delay (seconds) |
| `RETRY_MAX_DELAY` | `10.0` | Max backoff delay cap (seconds) |
| `LOG_BODY_MAX_BYTES` | `2048` | Max body bytes logged |
