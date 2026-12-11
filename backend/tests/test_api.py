import dataclasses

import httpx
import pytest
from fastapi.testclient import TestClient

from stuckbuddy.api import Services, create_app
from stuckbuddy.codeforces import CodeforcesClient, CodeforcesError
from stuckbuddy.store import Store


@pytest.fixture(scope="module")
def client(settings):
    svc = Services(settings, store=Store(":memory:"))
    return TestClient(create_app(svc))


def test_health(client):
    assert client.get("/api/health").json()["ok"] is True


def test_profile_and_weaknesses(client):
    prof = client.get("/api/profile/gowtham").json()
    assert prof["user"]["handle"] == "gowtham"
    assert prof["summary"]["solved"] > 0 and prof["rating_history"]

    weak = client.get("/api/weaknesses/gowtham").json()
    assert weak["tags"][0]["weakness"] >= weak["tags"][-1]["weakness"]
    assert weak["stuck"]


def test_hint_flow_logs_history(client):
    stuck = client.get("/api/weaknesses/gowtham").json()["stuck"][0]
    for level in (1, 2, 3):
        r = client.post("/api/hint", json={"problem_key": stuck["key"], "level": level, "handle": "gowtham"})
        assert r.status_code == 200
        body = r.json()
        assert body["guardrail"]["passed"] and body["sources"]
    history = client.get("/api/hints/gowtham").json()["hints"]
    assert [h["level"] for h in history[:3]] == [3, 2, 1]


def test_hint_unknown_problem_is_404(client):
    assert client.post("/api/hint", json={"problem_key": "99999Z", "level": 1}).status_code == 404


def test_practice_and_review(client):
    recs = client.get("/api/practice/gowtham").json()["recommendations"]
    assert 1 <= len(recs) <= 3
    tag = recs[0]["tag"]
    r = client.post("/api/practice/gowtham/review", json={"tag": tag, "outcome": "first_try"})
    assert r.json()["interval_days"] == 1
    topics = client.get("/api/practice/gowtham").json()["topics"]
    assert any(t["tag"] == tag and not t["due"] for t in topics)
    bad = client.post("/api/practice/gowtham/review", json={"tag": tag, "outcome": "meh"})
    assert bad.status_code == 422


def test_live_client_reports_api_errors_and_caches(settings, tmp_path):
    live = dataclasses.replace(settings, offline=False, data_dir=tmp_path)
    live = dataclasses.replace(live, codeforces_min_interval=0.0)
    calls = []

    def handler(request: httpx.Request):
        calls.append(request.url.path)
        if "user.info" in request.url.path:
            return httpx.Response(400, json={"status": "FAILED", "comment": "handles: User with handle x not found"})
        return httpx.Response(200, json={"status": "OK", "result": []})

    cf = CodeforcesClient(live, http=httpx.Client(transport=httpx.MockTransport(handler)))
    with pytest.raises(CodeforcesError, match="not found"):
        cf.user_info("x")
    assert cf.user_rating("someone") == []
    assert cf.user_rating("someone") == []  # second call is served from the cache
    assert calls.count("/api/user.rating") == 1


def test_demo_handle_uses_fixtures_in_live_mode(settings, tmp_path):
    live = dataclasses.replace(settings, offline=False, data_dir=tmp_path, demo_handle="demo")

    def handler(request: httpx.Request):
        raise AssertionError(f"demo handle must not hit the network: {request.url}")

    cf = CodeforcesClient(live, http=httpx.Client(transport=httpx.MockTransport(handler)))
    assert cf.user_info("Demo").handle == "Demo"
    assert cf.user_submissions("demo")


def test_hint_falls_back_to_problem_from_submissions(settings):
    svc = Services(settings, store=Store(":memory:"))
    svc.__dict__["problemset"] = []  # pretend the problemset doesn't contain it
    client = TestClient(create_app(svc))
    stuck = client.get("/api/weaknesses/gowtham").json()["stuck"][0]
    r = client.post("/api/hint", json={"problem_key": stuck["key"], "level": 1, "handle": "gowtham"})
    assert r.status_code == 200
