"""Exercise the Dockerfile's actual health command against a local HTTP server."""
import json
from pathlib import Path
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import pytest

ROOT = Path(__file__).resolve().parents[1]

def health_command(port, timeout=5):
    line = re.search(r'^  CMD (.+)$', (ROOT / 'Dockerfile').read_text(), re.MULTILINE)
    command = json.loads(line.group(1))
    assert command[0] == 'python3'
    command[0] = sys.executable
    command[-1] = command[-1].replace('127.0.0.1:9100', f'127.0.0.1:{port}').replace('timeout=5', f'timeout={timeout}')
    return command

@pytest.mark.parametrize('status,delay,expected', [(200,0,0), (503,0,1), (200,.5,1)])
def test_healthcheck_http_response_and_timeout(status, delay, expected):
    paths=[]
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            paths.append(self.path)
            time.sleep(delay)
            self.send_response(status); self.send_header('Content-Length','0'); self.end_headers()
        def log_message(self,*args):pass
    server = ThreadingHTTPServer(('127.0.0.1',0), Handler)
    thread = threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:
        result = subprocess.run(health_command(server.server_port, .1 if delay else 5), capture_output=True, timeout=3)
        assert (result.returncode != 0) == bool(expected)
        assert paths == ['/metrics']
    finally:
        server.shutdown();server.server_close();thread.join()

def test_healthcheck_connection_refused():
    server = ThreadingHTTPServer(('127.0.0.1',0),BaseHTTPRequestHandler)
    port=server.server_port;server.server_close()
    result=subprocess.run(health_command(port),capture_output=True,timeout=3)
    assert result.returncode != 0
