# Smart Irrigation System — IoT + Machine Learning

A beginner-friendly prototype containing:
- ESP32 firmware for soil moisture and DHT22 readings
- Flask API and web dashboard
- Random Forest demonstration model
- Optional MongoDB history storage

## Hardware assumed
- ESP32 DevKit V1
- Capacitive soil moisture sensor with analog output
- DHT22 temperature/humidity sensor
- Compatible relay module
- Low-voltage DC pump and suitable separate power supply

## 1. Install software
Install:
- Python 3.10 or newer
- MongoDB Community Server (optional for dashboard operation; required for persistent history)
- Arduino IDE and ESP32 board support
- VS Code (recommended)

## 2. Set up Python backend (Windows PowerShell)
Open a terminal in this project folder:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python train_model.py
python app.py
```

If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`, then activate again.

Open http://127.0.0.1:5000 to see the dashboard.

If MongoDB is installed and running locally, the app stores sensor history in:
- Database: SmartIrrigationDB
- Collection: sensor_readings

The app can start without MongoDB, but history will not persist.

## 3. Configure ESP32
Open `iot/irrigation_esp32.ino` in Arduino IDE.
Install these libraries through Library Manager:
- DHT sensor library by Adafruit
- Adafruit Unified Sensor
- ArduinoJson

Edit:
- `WIFI_SSID`
- `WIFI_PASSWORD`
- `SERVER_URL`

Find your computer IPv4 address using `ipconfig`. Use that address in SERVER_URL, for example `http://192.168.1.5:5000`. The computer and ESP32 must be on the same Wi-Fi network. Allow Python/Flask through the Windows firewall on a private network.

Select your ESP32 board and COM port, upload, then open Serial Monitor at 115200 baud.

## 4. Sensor wiring
Example ESP32 pins:
- Soil sensor AO -> GPIO 34
- DHT22 DATA -> GPIO 4
- Relay IN -> GPIO 26
- Sensor grounds -> ESP32 GND
- Sensor VCC -> voltage supported by that specific module

Some DHT22 bare sensors require a pull-up resistor; many modules already include one.

## 5. Calibration and safety — read before connecting pump
- Soil moisture ADC values vary by sensor, soil, supply voltage, and installation. Record raw readings in dry soil and thoroughly moist soil, then update `DRY_RAW` and `WET_RAW` in the sketch.
- Confirm whether your relay is active-LOW or active-HIGH before connecting a pump.
- Test the relay with the pump disconnected first.
- Use a relay rated for the pump's DC voltage and starting current. Use a separate correctly rated pump supply; never power the pump from an ESP32 GPIO.
- Keep electronics dry, use proper enclosures, fusing and strain relief, and provide a physical emergency disconnect.
- This prototype has no independent maximum-run timer, tank-empty sensor, or leak detection. Do not leave a real pump unattended.
- Start with a low-voltage DC pump. Do not work with exposed mains wiring.

## 6. Machine Learning limitation
`backend/train_model.py` generates synthetic demonstration data with illustrative labels. It proves the software pipeline only; it is not a validated agricultural model. Do not rely on its prediction to irrigate valuable crops. Collect labelled data for the crop, soil type, sensor calibration and local conditions, then retrain and validate before operational use.

## 7. API endpoints
- `GET /api/status` — latest reading and system status
- `POST /api/sensor-data` — ESP32 submits readings
- `GET /api/control` — ESP32 retrieves pump command
- `POST /api/manual-control` — dashboard manual pump command
- `POST /api/auto-mode` — return to automatic mode
- `GET /api/history` — recent readings from MongoDB

Example sensor payload:
```json
{"moisture": 28, "temperature": 32.5, "humidity": 45}
```

## 8. Troubleshooting
- Dashboard cannot connect: make sure Flask is running at port 5000.
- ESP32 cannot reach server: check computer IPv4 address, same Wi-Fi network, and Windows firewall.
- MongoDB history unavailable: start MongoDB service and restart Flask.
- Moisture always 0 or 100: calibrate `DRY_RAW` and `WET_RAW`.
- Relay switches opposite to expected: verify relay active level and change `RELAY_ON` / `RELAY_OFF`.
