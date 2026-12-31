# Smart Agriculture Monitoring

A simulated ESP32 reports soil moisture over MQTT. A Flask backend stores it in SQLite and
serves a web page that shows DRY or OK and switches a simulated pump.

## Architecture

```mermaid
flowchart LR
  E[ESP32 in Wokwi<br>potentiometer + LED] <-->|MQTT| B[MQTT broker]
  B <--> F[Flask backend]
  F --> D[(SQLite)]
  F <-->|HTTP| W[Web page]
```

| Topic | Direction | Payload |
|---|---|---|
| `<prefix>/telemetry` | ESP32 to backend, every 5 s | `{"moisture":42,"pump":false}` |
| `<prefix>/pump/set` | backend to ESP32 | `ON` or `OFF` |

The sensor (potentiometer) and pump (LED) are **simulated**.

## Requirements
Docker with Docker Compose, Git, a web browser and a [Wokwi](https://wokwi.com) account.

## Setup and run
1. Copy `.env.example` to `.env` and change `MQTT_PREFIX` to something unique.
2. In Wokwi, create an ESP32 Arduino project. Copy in `esp32/sketch.ino` and `esp32/diagram.json`,
   and add the `PubSubClient` library in the Library Manager.
3. Set `TOPIC_PREFIX` in the sketch to the same value as `MQTT_PREFIX`, then start the simulation.
4. In the project root folder run `docker compose up -d --build`.
5. Open http://localhost:5000.

Check the containers with `docker compose ps` (backend should show `healthy`).
Logs: `docker compose logs backend`. Stop: `docker compose down`.

`test.mosquitto.org` is a public test broker: anyone who knows your prefix can read or send
messages. Do not send anything private.

## Test without Wokwi (local broker)
Set `MQTT_HOST=mosquitto` in `.env`, run `docker compose up -d`, then:

```
docker compose exec mosquitto mosquitto_pub -t farm-CHANGE-ME/telemetry -m '{"moisture":20}'
```

Use your own prefix. The page should show 20% and DRY.

## Automated tests
```
cd backend
pip install -r requirements-dev.txt
python -m pytest -v
```
GitHub Actions runs these tests and a Docker build on every push and pull request.

## Demonstration
1. Turn the potentiometer and watch the percentage change on the web page.
2. Go below 35% to show the DRY warning.
3. Press **Pump ON** and show the LED lighting up in Wokwi.
4. Show the successful run in the GitHub Actions tab.
