# app.py

import os
import threading
import time
import yaml
from flask import Flask, jsonify, render_template, request, Response, stream_with_context
# ADDED: CORS is essential for your React frontend to communicate with this backend.
from flask_cors import CORS
from sensors.ph_sensor_ads1115 import PH_Sensor_ADS1115
from sensors.simple_turbidity_sensor import SimpleTurbiditySensor
from sensors.tds_sensor_ads1115 import TDSSensorADS1115
from utils.camera_service import CameraService
from controls.water_pump import WaterPump
from controls.stepper_28byj48 import Stepper28BYJ48
from ml.chat_ai_service import stream_gemini_response

# Temperature sensor import (DS18B20). Use a safe fallback on non-Pi systems.
try:
    from sensors.temperature_sensor import DS18B20
except (ImportError, RuntimeError): # IMPROVED: Catch both import and runtime errors
    print("WARNING: Could not import or initialize DS18B20. Temperature readings will be disabled.")
    # This mock class ensures the rest of the app doesn't crash
    class DS18B20:
        def read_temperature(self):
            return None

# Global state dictionary for sensor readings
sensor_state = {"ph": None, "tds": None, "turb": None, "temp": None, "error": None}
# Flag to ensure the polling thread is started only once
_started = False

# Initialize temperature sensor globally
try:
    temp_sensor = DS18B20()
except RuntimeError as e:
    print(f"Warning: {e}")
    temp_sensor = None

def load_config():
    # Assuming config.yaml is in a 'config' folder at the project root
    cfg_path = os.path.join(os.path.dirname(__file__), "..", "config", "config.yaml")
    with open(cfg_path) as f:
        return yaml.safe_load(f)

def create_app():
    global _started
    app = Flask(__name__, static_folder="../static", template_folder="../templates")
    # ADDED: Initialize CORS, allowing all origins for development.
    # For production, you might restrict this to your frontend's domain.
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    # Initialize hardware variables
    adc = None
    ch = {}
    pump = None
    valve = None
    cfg = None
    tds_sensor = None
    camera_service = None
    stepper = None

    try:
        cfg = load_config()
        
        # Hardware Initialization with error handling
        try:
            ph_sensor = PH_Sensor_ADS1115(
                i2c_address=cfg["adc"]["address"],
                gain=cfg["adc"].get("gain", 1),
                data_rate=cfg["adc"].get("data_rate", 128)
            )
            print(f"✅ pH Sensor with ADS1115 initialized: Address=0x{cfg['adc']['address']:02x}")
        except Exception as e:
            print(f"Warning: pH Sensor initialization failed: {e}")
            ph_sensor = None

        try:
            turbidity_sensor = SimpleTurbiditySensor(
                i2c_address=cfg["adc"]["address"],
                channel=cfg["adc"]["channels"]["turbidity"],
                gain=cfg["adc"].get("gain", 1),
                data_rate=cfg["adc"].get("data_rate", 128)
            )
            print(f"✅ Simple Turbidity Sensor initialized: Channel={cfg['adc']['channels']['turbidity']}")
        except Exception as e:
            print(f"Warning: Turbidity Sensor initialization failed: {e}")
            turbidity_sensor = None

        try:
            tds_sensor = TDSSensorADS1115(
                i2c_address=cfg["adc"]["address"],
                channel=cfg["adc"]["channels"]["tds"],
                gain=cfg["adc"].get("gain", 1),
                data_rate=cfg["adc"].get("data_rate", 128)
            )
            print(f"✅ TDS Sensor ADS1115 initialized: Channel={cfg['adc']['channels']['tds']}")
        except Exception as e:
            print(f"Warning: TDS Sensor initialization failed: {e}")
            tds_sensor = None

        # Initialize camera service
        try:
            camera_service = CameraService(cfg)
            if camera_service and camera_service.enabled:
                print("✅ Camera service initialized")
            else:
                print("ℹ️ Camera service disabled or unavailable")
        except Exception as e:
            print(f"Warning: Camera service initialization failed: {e}")
            camera_service = None

        try:
            # Enhanced water pump with safety features
            pump = WaterPump(
                pump_pin=cfg["gpio"]["pump_pin"], 
                active_high=cfg["gpio"]["relay_active_high"],
                max_runtime_minutes=cfg.get("pump_settings", {}).get("max_runtime_minutes", 30),
                cooldown_minutes=cfg.get("pump_settings", {}).get("cooldown_minutes", 5)
            )
            
            # Set up pump callbacks for logging
            pump.set_callbacks(
                on_start=lambda: print("💧 Water pump started"),
                on_stop=lambda: print("💧 Water pump stopped"),
                on_safety=lambda reason: print(f"⚠️ Pump safety shutdown: {reason}")
            )
            
            # Simple valve control (keeping original Relay for valve)
            from controls.relay import Relay
            valve = Relay(cfg["gpio"]["valve_pin"], active_high=cfg["gpio"]["relay_active_high"])
            
            print(f"✅ Enhanced water pump initialized: GPIO {cfg['gpio']['pump_pin']}")
            print(f"✅ Valve control initialized: GPIO {cfg['gpio']['valve_pin']}")
            
        except Exception as e:
            print(f"Warning: Control initialization failed: {e}")
            pump = valve = None

        # Initialize stepper (28BYJ-48 via ULN2003)
        try:
            st_cfg = cfg.get("stepper") or {}
            if st_cfg.get("enabled"):
                pins = st_cfg.get("pins") or {}
                stepper = Stepper28BYJ48(
                    in1=int(pins.get("in1")),
                    in2=int(pins.get("in2")),
                    in3=int(pins.get("in3")),
                    in4=int(pins.get("in4")),
                    step_delay_s=float(st_cfg.get("step_delay_s", 0.002)),
                )
                print("✅ Stepper (28BYJ-48) initialized")
            else:
                print("ℹ️ Stepper disabled in config")
        except Exception as e:
            print(f"Warning: Stepper initialization failed: {e}")
            stepper = None

    except Exception as e:
        print(f"Error loading config: {e}")
        # Continue without hardware features

    def _ensure_temp_sensor():
        """Try to (re)initialize the DS18B20 when it's not yet available."""
        global temp_sensor
        try:
            if temp_sensor is None:
                temp_sensor = DS18B20()
        except Exception as _:
            temp_sensor = None

    @app.route('/api/temperature')
    def get_temperature():
        global temp_sensor
        # Lazy (re)initialization if sensor appeared after app start
        if temp_sensor is None:
            _ensure_temp_sensor()
        if temp_sensor is None:
            return jsonify({'error': 'Temperature sensor not available', 'temperature': None})

        temp = temp_sensor.read_temperature()
        if temp is None:
            # One-time retry by reinitializing the driver in case the device just showed up
            _ensure_temp_sensor()
            temp = temp_sensor.read_temperature() if temp_sensor else None
            if temp is None:
                return jsonify({'error': 'Failed to read temperature', 'temperature': None})

        return jsonify({'temperature': round(temp, 2)})

    @app.route('/api/ph')
    def get_ph():
        if ph_sensor is None:
            return jsonify({'error': 'pH sensor not available', 'ph': None})
        
        try:
            # Get detailed pH reading
            ph_data = ph_sensor.read_ph_detailed(
                samples=cfg.get("ph_settings", {}).get("samples", 5),
                delay=cfg.get("ph_settings", {}).get("delay", 0.1)
            )
            
            if ph_data['status'] == 'success':
                return jsonify({
                    'ph': ph_data['ph'],
                    'voltage': ph_data['voltage'],
                    'raw': ph_data['raw'],
                    'samples': ph_data['samples'],
                    'status': 'success'
                })
            else:
                return jsonify({
                    'error': ph_data.get('error', 'Failed to read pH'),
                    'ph': None,
                    'status': 'error'
                })
                
        except Exception as e:
            return jsonify({'error': f'pH sensor error: {str(e)}', 'ph': None})

    @app.route('/api/tds')
    def get_tds():
        if tds_sensor is None:
            return jsonify({'error': 'TDS sensor not available', 'tds': None})
        
        try:
            tds_val = tds_sensor.read_tds()
            if tds_val is None:
                return jsonify({'error': 'Failed to read TDS', 'tds': None})
            
            return jsonify({'tds': round(tds_val, 2)})
        except Exception as e:
            return jsonify({'error': f'TDS sensor error: {str(e)}', 'tds': None})

    @app.route('/api/turbidity')
    def get_turbidity():
        if turbidity_sensor is None:
            return jsonify({'error': 'Turbidity sensor not available', 'turbidity': None})
        
        try:
            turb_val = turbidity_sensor.read_turbidity()
            if turb_val is None:
                return jsonify({'error': 'Failed to read turbidity', 'turbidity': None})
            
            return jsonify({'turbidity': round(turb_val, 2)})
        except Exception as e:
            return jsonify({'error': f'Turbidity sensor error: {str(e)}', 'turbidity': None})

    @app.get('/api/camera/snapshot')
    def camera_snapshot():
        if not camera_service or not camera_service.enabled:
            return jsonify({'error': 'Camera not available'}), 503
        jpeg = camera_service.get_jpeg()
        if not jpeg:
            return jsonify({'error': 'Failed to capture image'}), 500
        return Response(jpeg, mimetype='image/jpeg')

    @app.get('/api/camera/stream')
    def camera_stream():
        if not camera_service or not camera_service.enabled:
            return jsonify({'error': 'Camera not available'}), 503

        def mjpeg_generator():
            boundary = b'--frame\r\n'
            for frame in camera_service.frames():
                yield boundary
                yield b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n'

        return Response(mjpeg_generator(), mimetype='multipart/x-mixed-replace; boundary=frame')

    def poll():
        """Background thread to continuously poll sensors."""
        while True:
            try:
                # --- Read pH Sensor with ADS1115 ---
                if ph_sensor is not None:
                    ph_data = ph_sensor.read_ph_detailed(
                        samples=cfg.get("ph_settings", {}).get("samples", 5),
                        delay=cfg.get("ph_settings", {}).get("delay", 0.1)
                    )
                    ph_val = ph_data['ph'] if ph_data['status'] == 'success' else None
                else:
                    ph_val = None
                
                # --- Read Temperature Sensor ---
                if temp_sensor is None:
                    _ensure_temp_sensor()
                temp_val = temp_sensor.read_temperature() if temp_sensor else None

                # DESIGN NOTE: Applying a secondary calibration here is fine, but consider
                # moving this logic into the DS18B20 class itself for better encapsulation.
                if cfg and temp_val is not None:
                    temp_cal = cfg.get('calibration', {}).get('temp', {})
                    if temp_cal:
                        a = temp_cal.get('a', 1.0)
                        b = temp_cal.get('b', 0.0)
                        temp_val = a * temp_val + b

                # --- Read Turbidity Sensor ---
                turb_val = turbidity_sensor.read_turbidity() if turbidity_sensor else None

                # --- Read TDS Sensor ---
                tds_val = tds_sensor.read_tds() if tds_sensor else None

                # --- Update global state safely ---
                sensor_state["ph"] = round(ph_val, 3) if ph_val is not None else None
                sensor_state["tds"] = round(tds_val, 2) if tds_val is not None else None
                sensor_state["turb"] = round(turb_val, 2) if turb_val is not None else None
                sensor_state["temp"] = round(temp_val, 2) if temp_val is not None else None
                sensor_state["error"] = None # Clear previous error on success
            except Exception as e:
                # If any sensor fails, log the error to the state
                print(f"Error in polling thread: {e}") # Log to console for debugging
                sensor_state["error"] = str(e)
            
            time.sleep(2) # Wait before next poll

    # Start the polling thread only once
    if not _started:
        threading.Thread(target=poll, daemon=True).start()
        _started = True

    @app.route("/")
    def index():
        return render_template("index.html")

    @app.get("/api/sensors")
    def get_sensors():
        return jsonify(sensor_state)

    # Note: Individual sensor endpoints are now defined above with proper error handling

    @app.get("/api/control/state")
    def get_state():
        if pump is None or valve is None:
            return jsonify({"error": "Hardware not available", "pump": False, "valve": False})
        
        pump_status = pump.get_status() if pump else {"is_running": False}
        return jsonify({
            "pump": pump.is_running if pump else False, 
            "valve": valve.is_on if valve else False,
            "pump_info": pump_status
        })
    
    @app.get("/api/control/pump/status")
    def get_pump_status():
        if pump is None:
            return jsonify({"error": "Pump hardware not available"}), 503
        
        return jsonify(pump.get_status())

    # CORRECTED: This endpoint is now safe from invalid requests.
    @app.post("/api/control/pump")
    def set_pump():
        if pump is None:
            return jsonify({"error": "Pump hardware not available"}), 503
        
        data = request.get_json()
        if data is None or 'on' not in data:
            return jsonify({"error": "Invalid request. 'on' field is missing."}), 400
        
        on = bool(data.get("on"))
        
        if on:
            success = pump.start()
            if not success:
                status = pump.get_status()
                if status.get('cooldown_remaining_seconds'):
                    return jsonify({
                        "error": f"Pump in cooldown. {status['cooldown_remaining_seconds']:.0f} seconds remaining",
                        "pump": pump.is_running,
                        "status": "cooldown"
                    }), 429
                else:
                    return jsonify({
                        "error": "Failed to start pump",
                        "pump": pump.is_running,
                        "status": "error"
                    }), 500
        else:
            success = pump.stop()
            if not success:
                return jsonify({
                    "error": "Failed to stop pump",
                    "pump": pump.is_running,
                    "status": "error"
                }), 500
        
        return jsonify({
            "pump": pump.is_running, 
            "status": "success",
            "pump_info": pump.get_status()
        })

    # CORRECTED: This endpoint is also safe now.
    @app.post("/api/control/valve")
    def set_valve():
        if valve is None:
            return jsonify({"error": "Valve hardware not available"}), 503
        
        data = request.get_json()
        if data is None or 'on' not in data:
            return jsonify({"error": "Invalid request. 'on' field is missing."}), 400

        on = bool(data.get("on"))
        valve.on() if on else valve.off()
        return jsonify({"valve": valve.is_on, "status": "success"})

    # Stepper control endpoints
    @app.post("/api/stepper/step")
    def stepper_step():
        if stepper is None:
            return jsonify({"error": "Stepper not available"}), 503
        data = request.get_json() or {}
        if 'steps' not in data:
            return jsonify({"error": "'steps' is required"}), 400
        steps = int(data.get('steps'))
        clockwise = bool(data.get('clockwise', True))
        try:
            stepper.step(steps=abs(steps), clockwise=clockwise if steps >= 0 else not clockwise)
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.post("/api/stepper/rotate")
    def stepper_rotate():
        if stepper is None:
            return jsonify({"error": "Stepper not available"}), 503
        data = request.get_json() or {}
        if 'degrees' not in data:
            return jsonify({"error": "'degrees' is required"}), 400
        degrees = float(data.get('degrees'))
        clockwise = bool(data.get('clockwise', True))
        steps_per_rev = int((cfg.get('stepper') or {}).get('steps_per_rev', 4096))
        try:
            stepper.rotate_degrees(degrees=degrees, clockwise=clockwise, steps_per_rev=steps_per_rev)
            return jsonify({"status": "success"})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    @app.post("/api/chat")
    def ai_chat():
        data = request.get_json() or {}
        message = (data.get("message") or "").strip()
        if not message:
            return jsonify({"error": "'message' is required"}), 400
        history = data.get("history") or []

        def generate():
            try:
                for chunk in stream_gemini_response(message, history):
                    yield chunk
            except Exception as exc:
                print(f"Chat assistant error: {exc}")
                yield f"\n[error] {exc}"

        return Response(stream_with_context(generate()), mimetype="text/plain")

    return app

if __name__ == "__main__":
    app = create_app()
    # Use port 5000 as a common convention for Flask dev servers
    app.run(host="0.0.0.0", port=5000)
