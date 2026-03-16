#!/usr/bin/env python3
"""
Quick viewer for the DroidCam / IP Webcam JPEG endpoint defined in config.yaml.
Press 'q' to exit.
"""
import argparse
from pathlib import Path

import cv2
import numpy as np
import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "config.yaml"


def load_config(path: Path) -> dict:
    with path.open() as f:
        return yaml.safe_load(f)


def main():
    parser = argparse.ArgumentParser(description="Simple IP camera viewer")
    parser.add_argument(
        "--url",
        help="Override IP camera JPEG endpoint (defaults to config.yaml camera.ip_url)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        help="Request timeout in seconds (defaults to camera.ip_timeout)",
    )
    args = parser.parse_args()

    cfg = load_config(CONFIG_PATH)
    cam_cfg = cfg.get("camera", {}) or {}
    url = args.url or cam_cfg.get("ip_url")
    timeout = args.timeout or float(cam_cfg.get("ip_timeout", 2.0))

    if not url:
        raise SystemExit("camera.ip_url is not set in config.yaml and --url was not provided")

    session = requests.Session()
    window = "BlueRoot AI - DroidCam"

    print(f"Streaming from {url}. Press 'q' to exit.")
    while True:
        try:
            resp = session.get(url, timeout=timeout)
            resp.raise_for_status()
            arr = np.asarray(bytearray(resp.content), dtype=np.uint8)
            frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if frame is None:
                print("Received frame could not be decoded")
                continue
            cv2.imshow(window, frame)
            if (cv2.waitKey(1) & 0xFF) == ord("q"):
                break
        except KeyboardInterrupt:
            break
        except Exception as exc:
            print(f"[viewer] Error fetching frame: {exc}")

    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()


