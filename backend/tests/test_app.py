from app import create_app, parse_reading, save_reading, soil_status


def test_dry_threshold():
    assert soil_status(34) == "DRY"
    assert soil_status(35) == "OK"


def test_bad_messages_are_rejected():
    assert parse_reading('{"moisture": 50, "pump": true}') == (50, True)
    assert parse_reading("hello") is None
    assert parse_reading('{"moisture": 150}') is None


def test_latest_reading_api(tmp_path):
    db = str(tmp_path / "test.db")
    client = create_app(db, lambda state: True).test_client()
    assert client.get("/api/latest").status_code == 404
    save_reading(db, 20, False)
    data = client.get("/api/latest").get_json()
    assert data["moisture"] == 20
    assert data["status"] == "DRY"


def test_pump_command(tmp_path):
    sent = []
    publish = lambda state: sent.append(state) or True
    client = create_app(str(tmp_path / "test.db"), publish).test_client()
    assert client.post("/api/pump", json={"state": "ON"}).status_code == 202
    assert client.post("/api/pump", json={"state": "MAYBE"}).status_code == 400
    assert sent == ["ON"]
