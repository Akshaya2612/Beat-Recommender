import json
import shutil
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
for sub in ("crawler", "embed"):
    sys.path.insert(0, str(ROOT / sub))

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")


# ----------------------------------------------------------- fake Deezer API
class _DeezerHandler(BaseHTTPRequestHandler):
    """ISRC ending in ...0 -> not found, ...1 -> no preview, otherwise a match.
    Every 37th request answers 'quota exceeded' like the real API, and every 11th preview
    download answers 429 like the CDN."""
    calls = 0
    lock = threading.Lock()

    def log_message(self, *a):
        pass

    def do_GET(self):
        with self.lock:
            type(self).calls += 1
            n = type(self).calls
        if self.path.startswith("/track/isrc:"):
            i = int(self.path.split(":")[1][-3:])
            if n % 37 == 0:
                body = {"error": {"type": "Exception", "message": "Quota limit exceeded", "code": 4}}
            elif i % 10 == 0:
                body = {"error": {"type": "DataException", "message": "no data", "code": 800}}
            elif i % 10 == 1:
                body = {"id": i, "bpm": 0, "preview": ""}
            else:
                host = self.headers["Host"]
                body = {"id": i, "bpm": 120.5, "preview": f"http://{host}/preview/{i}.mp3"}
            data = json.dumps(body).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
        elif n % 11 == 0:                       # the preview CDN sometimes says "too many requests"
            data = b"slow down"
            self.send_response(429)
            self.send_header("Retry-After", "0")
        else:
            data = b"\xff\xfb" + b"x" * 20000
            self.send_response(200)
        self.end_headers()
        self.wfile.write(data)


@pytest.fixture
def deezer():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _DeezerHandler)
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


# --------------------------------------------------------- fake blob storage
class _Blob:
    def __init__(self, b):
        self.b = b

    def readall(self):
        return self.b


class _Item:
    def __init__(self, name):
        self.name = name


class FakeContainer:
    """Minimal stand-in for azure.storage.blob.ContainerClient."""
    def __init__(self):
        self.store = {}

    def download_blob(self, name):
        if name not in self.store:
            raise KeyError(name)
        return _Blob(self.store[name])

    def upload_blob(self, name, data, overwrite=False):
        self.store[name] = data

    def list_blobs(self, name_starts_with=""):
        return [_Item(n) for n in sorted(self.store) if n.startswith(name_starts_with)]


@pytest.fixture
def blob():
    return FakeContainer()


# ------------------------------------------------------------- audio files
@pytest.fixture(scope="session")
def audio(tmp_path_factory):
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg not installed")
    d = tmp_path_factory.mktemp("audio")
    specs = {
        "preview30.mp3": ["-f", "lavfi", "-i", "sine=f=440:d=30", "-b:a", "128k"],
        "preview29.mp3": ["-f", "lavfi", "-i", "sine=f=220:d=29.6"],
        "song200.m4a": ["-f", "lavfi", "-i", "sine=f=330:d=200"],
        "mic12.webm": ["-f", "lavfi", "-i", "sine=f=550:d=12", "-c:a", "libopus"],
        "short4.wav": ["-f", "lavfi", "-i", "sine=f=660:d=4"],
        # a click every 0.5 s = 120 BPM, for the tempo estimator
        "beat120.mp3": ["-f", "lavfi", "-i",
                        "aevalsrc='if(lt(mod(t\\,0.5)\\,0.03)\\,0.9*sin(2*PI*80*t)\\,0)':d=30:s=24000"],
    }
    for name, args in specs.items():
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args, str(d / name)], check=True)
    return {name: (d / name).read_bytes() for name in specs}
