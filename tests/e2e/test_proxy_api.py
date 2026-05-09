def test_list_leagues(client):
    resp = client.post(
        "/proxy/execute", json={"operationType": "ListLeagues", "payload": {}}
    )
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body["data"], list)
    assert body["data"][0]["leagueShortcut"] == "bl1"
    assert body["meta"]["operation"] == "ListLeagues"
    assert body["meta"]["upstreamStatus"] == 200
    assert "requestId" in body["meta"]
    assert "latencyMs" in body["meta"]


def test_get_league_matches(client):
    resp = client.post(
        "/proxy/execute",
        json={
            "operationType": "GetLeagueMatches",
            "payload": {"leagueShortcut": "bl1", "season": "2023"},
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert isinstance(body["data"], list)
    assert body["data"][0]["leagueShortcut"] == "bl1"
    assert body["meta"]["operation"] == "GetLeagueMatches"


def test_get_team(client):
    resp = client.post(
        "/proxy/execute",
        json={"operationType": "GetTeam", "payload": {"teamId": 7}},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["data"]) == 1
    assert body["data"][0]["teamId"] == 7
    assert body["meta"]["operation"] == "GetTeam"


def test_get_match(client):
    resp = client.post(
        "/proxy/execute",
        json={"operationType": "GetMatch", "payload": {"matchId": 42}},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["data"]) == 1
    assert body["data"][0]["matchId"] == 42
    assert body["meta"]["operation"] == "GetMatch"


def test_unknown_operation_returns_400(client):
    resp = client.post(
        "/proxy/execute", json={"operationType": "FakeOp", "payload": {}}
    )
    assert resp.status_code == 400
    assert "FakeOp" in resp.json()["detail"]


def test_missing_payload_field_returns_400(client):
    resp = client.post(
        "/proxy/execute",
        json={"operationType": "GetMatch", "payload": {}},
    )
    assert resp.status_code == 400
    assert "matchId" in resp.json()["detail"]


def test_upstream_failure_returns_502(failing_client):
    resp = failing_client.post(
        "/proxy/execute", json={"operationType": "ListLeagues", "payload": {}}
    )
    assert resp.status_code == 502
    assert resp.json()["detail"] == "Upstream error"


def test_correlation_id_echoed_in_response_header(client):
    resp = client.post(
        "/proxy/execute",
        json={"operationType": "ListLeagues", "payload": {}},
        headers={"x-correlation-id": "test-corr-123"},
    )
    assert resp.headers.get("x-correlation-id") == "test-corr-123"


def test_correlation_id_generated_when_absent(client):
    resp = client.post(
        "/proxy/execute", json={"operationType": "ListLeagues", "payload": {}}
    )
    assert "x-correlation-id" in resp.headers
