import json
import tempfile
import threading
import time
import unittest
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from fastapi.testclient import TestClient
from receiver import Store, fetch, make_app
from rover_contract import CHANNELS

def snapshot(**updates):
    data = dict(rover_id="RJ-ROVER-01", sensor_model="AS7341", data_source="live_rover",
                measurement_type="raw_counts", uptime_ms=10000, sample_id=7, movement="S",
                spectral_connected=True, spectral_valid=True, spectral_age_ms=100,
                spectral_data=dict.fromkeys(CHANNELS, 777), gps_connected=True,
                gps_fix=True, latitude=13., longitude=77.)
    return dict(data, **updates)


class ReceiverTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"test.sqlite"
        self.store = Store(self.path)

    def test_cached_and_restart(self):
        self.assertEqual(self.store.accept(snapshot(),"now"),"saved")
        self.assertEqual(Store(self.path).accept(snapshot(),"later"),"duplicate")
        self.assertEqual(len(self.store.rows(50)),1)

    def test_reboot(self):
        for s in (snapshot(),snapshot(uptime_ms=500),snapshot(boot_id="a"*32)):
            self.assertEqual(self.store.accept(s,"now"),"saved")

    def test_rejections(self):
        for change in (dict(movement="F"),dict(spectral_connected=False),dict(spectral_valid=False),
                       dict(spectral_age_ms=1600),dict(spectral_data=None),dict(sensor_model="AS7265x"),
                       dict(spectral_data=dict.fromkeys(CHANNELS,18000))):
            self.store.accept(snapshot(**change),"now")
        self.assertFalse(self.store.rows(5))

    def test_location(self):
        for i, (extra, expected) in enumerate([
            ({},None), (dict(sample_gps_fix=False),None),
            (dict(sample_gps_fix=True,sample_latitude=12.,sample_longitude=75.,sample_gps_age_ms=12),12.),
            (dict(sample_gps_fix=True,sample_latitude=100.,sample_longitude=75.,sample_gps_age_ms=12),None),
            (dict(sample_gps_fix=True,sample_latitude=12.,sample_longitude=75.,sample_gps_age_ms=5000),None)]):
            self.store.accept(snapshot(sample_id=i+1,**extra),"now")
            self.assertEqual(self.store.rows(1)[0]["latitude"],expected)

    def test_http_poll_api_disconnect(self):
        broken = threading.Event()
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if self.path != "/data" or broken.is_set():
                    self.send_error(503)
                    return
                self.send_response(200)
                self.end_headers()
                self.wfile.write(json.dumps(snapshot()).encode())
            def log_message(self,*args):
                pass
        with ThreadingHTTPServer(("127.0.0.1",0),Handler) as fixture:
            t = threading.Thread(target=fixture.serve_forever,daemon=True)
            t.start()
            try:
                def read():
                    return fetch(f"http://127.0.0.1:{fixture.server_port}/data")
                with TestClient(make_app(self.path,read,.03)) as api:
                    def wait_for(check):
                        for _ in range(100):
                            if check(): return
                            time.sleep(.02)
                        self.fail("poll state timeout")
                    wait_for(lambda: api.get("/api/v1/rover/status").json()["result"]=="duplicate")
                    broken.set()
                    wait_for(lambda: not api.get("/api/v1/rover/status").json()["connected"])
                    self.assertIsNone(api.get("/api/v1/rover/status").json()["telemetry"])
                    rows=api.get("/api/v1/samples").json()
                    self.assertEqual(len(rows),1)
                    self.assertEqual(rows[0]["status"],"Unclassified")
                    broken.clear()
                    wait_for(lambda: api.get("/api/v1/rover/status").json()["connected"])
            finally:
                fixture.shutdown()
                t.join()
