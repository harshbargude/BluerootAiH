import threading
import time
from typing import Optional, Tuple

try:
    from picamera2 import Picamera2
    from picamera2.encoders import JpegEncoder
    from picamera2.outputs import FileOutput
    PICAM_AVAILABLE = True
except Exception:
    PICAM_AVAILABLE = False

try:
    import cv2
    import numpy as np
    OPENCV_AVAILABLE = True
except Exception:
    OPENCV_AVAILABLE = False

try:
    import requests
    REQUESTS_AVAILABLE = True
except Exception:
    requests = None  # type: ignore
    REQUESTS_AVAILABLE = False


class CameraService:
    def __init__(self, config: dict):
        camera_cfg = config.get("camera", {}) or {}
        self.enabled: bool = bool(camera_cfg.get("enabled", False))
        self.backend: str = str(camera_cfg.get("backend", "picamera2"))
        self.resolution: Tuple[int, int] = (
            int(camera_cfg.get("resolution", {}).get("width", 1280)),
            int(camera_cfg.get("resolution", {}).get("height", 720)),
        )
        self.framerate: int = int(camera_cfg.get("framerate", 15))
        self.rotation: int = int(camera_cfg.get("rotation", 0))
        self.jpeg_quality: int = int(camera_cfg.get("jpeg_quality", 85))
        self.device_index: int = int(camera_cfg.get("device_index", 0))
        self.ip_url: Optional[str] = camera_cfg.get("ip_url")
        self.ip_timeout: float = float(camera_cfg.get("ip_timeout", 2.0))

        self._lock = threading.Lock()
        self._cap = None
        self._picam2 = None
        self._session: Optional["requests.Session"] = None

        if not self.enabled:
            return

        if self.backend == "picamera2" and PICAM_AVAILABLE:
            self._init_picamera2()
        elif self.backend in ("opencv", "libcamera") and OPENCV_AVAILABLE:
            self._init_opencv()
        elif self.backend == "ip_camera" and REQUESTS_AVAILABLE:
            self._init_ip_camera()
        else:
            # Try best-effort fallback
            if PICAM_AVAILABLE:
                self.backend = "picamera2"
                self._init_picamera2()
            elif OPENCV_AVAILABLE:
                self.backend = "opencv"
                self._init_opencv()
            elif REQUESTS_AVAILABLE and self.ip_url:
                self.backend = "ip_camera"
                self._init_ip_camera()

    def _init_picamera2(self) -> None:
        try:
            self._picam2 = Picamera2()
            config = self._picam2.create_still_configuration(
                main={"size": self.resolution},
                buffer_count=2,
            )
            self._picam2.configure(config)
            self._picam2.start()
        except Exception as e:
            print(f"CameraService: Picamera2 init failed: {e}")
            self._picam2 = None

    def _init_opencv(self) -> None:
        try:
            cap = cv2.VideoCapture(self.device_index)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
            cap.set(cv2.CAP_PROP_FPS, self.framerate)
            if not cap.isOpened():
                raise RuntimeError("OpenCV capture not opened")
            self._cap = cap
        except Exception as e:
            print(f"CameraService: OpenCV init failed: {e}")
            self._cap = None

    def _init_ip_camera(self) -> None:
        if not self.ip_url:
            print("CameraService: IP camera backend selected but no ip_url provided")
            return

        # First, try to open the stream directly via OpenCV (works for MJPEG URLs like /video)
        if OPENCV_AVAILABLE:
            try:
                cap = cv2.VideoCapture(self.ip_url)
                if cap.isOpened():
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.resolution[0])
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.resolution[1])
                    cap.set(cv2.CAP_PROP_FPS, self.framerate)
                    self._cap = cap
                    print("CameraService: IP camera connected via OpenCV stream")
                    return
                cap.release()
            except Exception as e:
                print(f"CameraService: OpenCV IP stream init failed: {e}")
                self._cap = None

        # Fallback to HTTP snapshots (requires requests)
        if not REQUESTS_AVAILABLE:
            print("CameraService: requests module not available for IP camera snapshots")
            return
        try:
            self._session = requests.Session()
            resp = self._session.get(self.ip_url, timeout=self.ip_timeout)
            if resp.status_code != 200 or not resp.content:
                raise RuntimeError(f"IP camera returned status {resp.status_code}")
        except Exception as e:
            print(f"CameraService: IP camera snapshot init failed: {e}")
            self._session = None

    def get_jpeg(self) -> Optional[bytes]:
        if not self.enabled:
            return None
        with self._lock:
            if self._picam2 is not None:
                try:
                    # Capture array and encode to JPEG
                    frame = self._picam2.capture_array()
                    if self.rotation:
                        frame = self._rotate_frame(frame, self.rotation)
                    ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality]) if OPENCV_AVAILABLE else (False, None)
                    return bytes(buf) if ok else None
                except Exception as e:
                    print(f"CameraService: Picamera2 capture failed: {e}")
                    return None
            if self._cap is not None and OPENCV_AVAILABLE:
                ok, frame = self._cap.read()
                if not ok:
                    return None
                if self.rotation:
                    frame = self._rotate_frame(frame, self.rotation)
                ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality])
                return bytes(buf) if ok else None
            if self.backend == "ip_camera" and self._session and REQUESTS_AVAILABLE:
                try:
                    resp = self._session.get(self.ip_url, timeout=self.ip_timeout)
                    resp.raise_for_status()
                    jpeg = resp.content
                    if self.rotation and OPENCV_AVAILABLE:
                        frame = self._decode_frame(jpeg)
                        if frame is not None:
                            frame = self._rotate_frame(frame, self.rotation)
                            ok, buf = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), self.jpeg_quality])
                            return bytes(buf) if ok else jpeg
                    return jpeg
                except Exception as e:
                    print(f"CameraService: IP camera fetch failed: {e}")
                    time.sleep(0.2)
                    return None
        return None

    def frames(self):
        if not self.enabled:
            return
        while True:
            jpeg = self.get_jpeg()
            if jpeg is None:
                time.sleep(0.1)
                continue
            yield jpeg

    @staticmethod
    def _rotate_frame(frame, rotation_degrees: int):
        if rotation_degrees % 360 == 0:
            return frame
        if not OPENCV_AVAILABLE:
            return frame
        if rotation_degrees == 90:
            return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        if rotation_degrees == 180:
            return cv2.rotate(frame, cv2.ROTATE_180)
        if rotation_degrees == 270:
            return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return frame

    @staticmethod
    def _decode_frame(jpeg_bytes: bytes):
        if not OPENCV_AVAILABLE:
            return None
        arr = np.frombuffer(jpeg_bytes, dtype=np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return frame

    def shutdown(self) -> None:
        with self._lock:
            try:
                if self._picam2 is not None:
                    self._picam2.stop()
                    self._picam2.close()
            except Exception:
                pass
            try:
                if self._cap is not None:
                    self._cap.release()
            except Exception:
                pass
            self._session = None


