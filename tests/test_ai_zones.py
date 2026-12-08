import json
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from server.ai_zones import AIZonesError, _resized_size, suggest_zones, validate


class FakeClaude:
    """Stands in for anthropic.Anthropic(): records the request, returns a canned answer."""

    def __init__(self, data=None, stop_reason="end_turn"):
        self.data, self.stop_reason, self.calls = data, stop_reason, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self._create))

    def _create(self, **kw):
        self.calls.append(kw)
        return SimpleNamespace(stop_reason=self.stop_reason,
                               content=[SimpleNamespace(type="text", text=json.dumps(self.data))])


ANSWER = {"zones": [
    {"kind": "shelf", "name": "Javon 1", "points": [[300, 250], [500, 250], [500, 330], [300, 330]]},
    {"kind": "exit", "name": "Eshik", "points": [[20, 200], [120, 200], [120, 300], [20, 300]]},
    {"kind": "toilet", "name": "x", "points": [[0, 0], [9, 0], [9, 9]]},                  # unknown kind
    {"kind": "checkout", "name": "", "points": [[0, 0], [1, 0], [1, 1]]},                 # sliver
], "not_visible": ["checkout", "staff"], "note": "Kassa ko'rinmadi."}


def test_suggest_zones_request_and_validation():
    fc = FakeClaude(ANSWER)
    out = suggest_zones(np.zeros((360, 640, 3), np.uint8), fc)
    kw = fc.calls[0]
    assert kw["model"] == "claude-opus-5-5" and kw["fallbacks"] == "default"
    assert kw["output_config"]["format"]["type"] == "json_schema"
    assert kw["messages"][0]["content"][0]["type"] == "image" and "640x360" in kw["messages"][0]["content"][1]["text"]
    assert [z["kind"] for z in out["zones"]] == ["shelf", "exit"]
    assert set(out["not_visible"]) == {"checkout", "staff"} and out["note"]


def test_big_frame_is_resized_and_points_scaled_back():
    w, h = _resized_size(4000, 3000)
    assert (w, h) != (4000, 3000) and w <= 2576
    data = {"zones": [{"kind": "exit", "name": "Eshik", "points": [[0, 0], [w / 2, 0], [w / 2, h / 2], [0, h / 2]]}],
            "not_visible": [], "note": ""}
    out = suggest_zones(np.zeros((3000, 4000, 3), np.uint8), FakeClaude(data))
    xs = [p[0] for p in out["zones"][0]["points"]]
    assert max(xs) == pytest.approx(2000, abs=3)          # half of the ORIGINAL width


def test_points_clamped_into_frame():
    out = validate({"zones": [{"kind": "shelf", "name": "J", "points": [[-50, -5], [700, 0], [700, 400], [0, 400]]}]},
                   640, 360)
    pts = out["zones"][0]["points"]
    assert min(p[0] for p in pts) == 0 and max(p[0] for p in pts) == 639 and max(p[1] for p in pts) == 359


def test_refusal_is_an_error():
    with pytest.raises(AIZonesError):
        suggest_zones(np.zeros((360, 640, 3), np.uint8), FakeClaude(ANSWER, stop_reason="refusal"))


def test_webapp_ai_endpoint(tmp_path):
    from server.db import Database
    from server.settings import Settings
    from server.webapp import create_app
    from tests.test_server import OWNER, TOKEN, _init_data
    s = Settings(bot_token=TOKEN, secret_key="x" * 32, data_dir=tmp_path, ai_zones_per_hour=2)
    db = Database(s.db_path)
    st = db.create_store("D", 3)
    db.add_owner(st["id"], OWNER)
    cid = db.add_camera(st["id"], "K", "rtsp", "x")
    f = tmp_path / "media" / "frames" / f"{cid}.jpg"
    f.parent.mkdir(parents=True)
    cv2.imwrite(str(f), np.zeros((360, 640, 3), np.uint8))
    h = {"X-Init-Data": _init_data(OWNER)}

    off = TestClient(create_app(s, db, tg=SimpleNamespace(send_message=lambda *a: None)))
    assert off.get(f"/api/camera/{cid}", headers=h).json()["ai"] is False
    assert off.post(f"/api/camera/{cid}/ai-zones", headers=h).status_code == 503

    s.anthropic_api_key = "sk-test"
    fc = FakeClaude(ANSWER)
    on = TestClient(create_app(s, db, tg=SimpleNamespace(send_message=lambda *a: None), ai_client=fc))
    assert on.get(f"/api/camera/{cid}", headers=h).json()["ai"] is True
    assert on.post(f"/api/camera/{cid}/ai-zones", headers={"X-Init-Data": _init_data(999)}).status_code == 404
    r = on.post(f"/api/camera/{cid}/ai-zones", headers=h)
    assert r.status_code == 200 and len(r.json()["zones"]) == 2
    assert db.camera(cid)["zones_json"] is None              # only proposed, not saved
    assert on.post(f"/api/camera/{cid}/ai-zones", headers=h).status_code == 200
    assert on.post(f"/api/camera/{cid}/ai-zones", headers=h).status_code == 429   # hourly limit
