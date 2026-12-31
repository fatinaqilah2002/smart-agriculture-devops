import json
import os
import sqlite3
import time

import paho.mqtt.client as mqtt
from flask import Flask, jsonify, request

DRY_BELOW = int(os.getenv("DRY_BELOW", "35"))


def soil_status(moisture):
    return "DRY" if moisture < DRY_BELOW else "OK"


def parse_reading(payload):
    """Return (moisture, pump) or None if the message is not valid."""
    try:
        data = json.loads(payload)
        moisture, pump = data["moisture"], data.get("pump", False)
    except (ValueError, KeyError, TypeError, AttributeError):
        return None
    if type(moisture) not in (int, float) or not 0 <= moisture <= 100:
        return None
    if type(pump) is not bool:
        return None
    return moisture, pump


def query(db_path, sql, params=()):
    db = sqlite3.connect(db_path)
    try:
        with db:
            return db.execute(sql, params).fetchall()
    finally:
        db.close()


def init_db(db_path):
    query(db_path, "CREATE TABLE IF NOT EXISTS readings "
                   "(time REAL, moisture REAL, pump INTEGER)")


def save_reading(db_path, moisture, pump):
    query(db_path, "INSERT INTO readings VALUES (?, ?, ?)",
          (time.time(), moisture, int(pump)))


def create_app(db_path, publish_pump):
    app = Flask(__name__)
    init_db(db_path)

    @app.get("/")
    def index():
        return app.send_static_file("index.html")

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/api/latest")
    def latest():
        rows = query(db_path, "SELECT time, moisture, pump FROM readings "
                              "ORDER BY rowid DESC LIMIT 1")
        if not rows:
            return jsonify(error="no data yet"), 404
        when, moisture, pump = rows[0]
        return jsonify(moisture=moisture, pump=bool(pump),
                       status=soil_status(moisture),
                       age_seconds=round(time.time() - when))

    @app.post("/api/pump")
    def pump():
        body = request.get_json(silent=True)
        state = body.get("state") if isinstance(body, dict) else None
        if state not in ("ON", "OFF"):
            return jsonify(error="state must be ON or OFF"), 400
        if not publish_pump(state):
            return jsonify(error="MQTT broker not connected"), 503
        return jsonify(sent=state), 202

    return app


def start_mqtt(db_path, host, prefix):
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)

    def on_connect(client, userdata, flags, reason_code, properties):
        print(f"MQTT connection: {reason_code}", flush=True)
        client.subscribe(f"{prefix}/telemetry")

    def on_message(client, userdata, message):
        reading = parse_reading(message.payload)
        if reading:
            save_reading(db_path, *reading)

    client.on_connect = on_connect
    client.on_message = on_message
    client.connect_async(host, 1883)
    client.loop_start()

    def publish_pump(state):
        if not client.is_connected():
            return False
        client.publish(f"{prefix}/pump/set", state)
        return True

    return publish_pump


if __name__ == "__main__":
    db_path = os.getenv("DB_PATH", "readings.db")
    init_db(db_path)
    publish = start_mqtt(db_path,
                         os.getenv("MQTT_HOST", "test.mosquitto.org"),
                         os.getenv("MQTT_PREFIX", "farm-CHANGE-ME"))
    create_app(db_path, publish).run(host="0.0.0.0", port=5000)
