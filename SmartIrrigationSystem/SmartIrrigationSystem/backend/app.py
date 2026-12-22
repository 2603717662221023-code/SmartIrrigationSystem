from datetime import datetime, timezone
from pathlib import Path
import os

import joblib
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import PyMongoError

ROOT = Path(__file__).resolve().parent.parent
FRONTEND = ROOT / "frontend"
MODEL_PATH = Path(__file__).resolve().parent / "model.pkl"

app = Flask(__name__, static_folder=str(FRONTEND), static_url_path="")
CORS(app)

# The app can start without MongoDB, but history will not be persisted.
mongo_client = None
readings_collection = None
try:
    mongo_uri = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    mongo_client = MongoClient(mongo_uri, serverSelectionTimeoutMS=2000)
    mongo_client.admin.command("ping")
    readings_collection = mongo_client["SmartIrrigationDB"]["sensor_readings"]
    print("MongoDB connected.")
except Exception as exc:
    print(f"MongoDB unavailable; running without database history: {exc}")

if not MODEL_PATH.exists():
    raise RuntimeError("model.pkl not found. Run: python train_model.py")

model = joblib.load(MODEL_PATH)

latest_reading = None
pump_status = "OFF"
control_mode = "AUTO"
last_seen = None

def valid_number(data, key, low, high):
    try:
        value = float(data[key])
    except (KeyError, TypeError, ValueError):
        raise ValueError(f"{key} must be a number")
    if not low <= value <= high:
        raise ValueError(f"{key} must be between {low} and {high}")
    return value

@app.get("/")
def home():
    return send_from_directory(FRONTEND, "index.html")

@app.get("/api/status")
def status():
    return jsonify({
        "latest": latest_reading,
        "pump_status": pump_status,
        "mode": control_mode,
        "last_seen": last_seen,
        "database_connected": readings_collection is not None
    })

@app.post("/api/sensor-data")
def sensor_data():
    global latest_reading, pump_status, last_seen

    data = request.get_json(silent=True) or {}
    try:
        moisture = valid_number(data, "moisture", 0, 100)
        temperature = valid_number(data, "temperature", -10, 60)
        humidity = valid_number(data, "humidity", 0, 100)
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    prediction = int(model.predict([[moisture, temperature, humidity]])[0])
    irrigation_required = bool(prediction)

    # Automatic mode only changes the requested pump state.
    # The ESP32 is responsible for physically switching the relay.
    if control_mode == "AUTO":
        pump_status = "ON" if irrigation_required else "OFF"

    now = datetime.now(timezone.utc).isoformat()
    latest_reading = {
        "moisture": round(moisture, 1),
        "temperature": round(temperature, 1),
        "humidity": round(humidity, 1),
        "irrigation_required": irrigation_required,
        "pump_status": pump_status,
        "mode": control_mode,
        "timestamp": now
    }
    last_seen = now

    if readings_collection is not None:
        try:
            readings_collection.insert_one(dict(latest_reading))
        except PyMongoError as exc:
            app.logger.warning("Could not save reading: %s", exc)

    return jsonify({
        "message": "Sensor data received",
        "irrigation_required": irrigation_required,
        "pump_status": pump_status,
        "mode": control_mode
    })

@app.get("/api/control")
def get_control():
    return jsonify({"pump_status": pump_status, "mode": control_mode})

@app.post("/api/manual-control")
def manual_control():
    global pump_status, control_mode
    data = request.get_json(silent=True) or {}
    requested = data.get("pump_status")
    if requested not in ("ON", "OFF"):
        return jsonify({"error": "pump_status must be ON or OFF"}), 400

    control_mode = "MANUAL"
    pump_status = requested
    return jsonify({"message": "Manual command updated", "pump_status": pump_status, "mode": control_mode})

@app.post("/api/auto-mode")
def auto_mode():
    global control_mode, pump_status
    control_mode = "AUTO"
    # Do not turn the pump on until a fresh sensor reading is evaluated.
    pump_status = "OFF"
    return jsonify({"message": "Automatic mode enabled", "pump_status": pump_status, "mode": control_mode})

@app.get("/api/history")
def history():
    if readings_collection is None:
        return jsonify({"history": [], "message": "MongoDB is not connected"}), 503
    try:
        docs = list(readings_collection.find({}, {"_id": 0}).sort("timestamp", -1).limit(50))
        docs.reverse()
        return jsonify({"history": docs})
    except PyMongoError:
        return jsonify({"error": "Could not read history"}), 500

if __name__ == "__main__":
    # Use 0.0.0.0 so ESP32 on the same Wi-Fi network can reach this computer.
    app.run(host="0.0.0.0", port=5000, debug=False)
