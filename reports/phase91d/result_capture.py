"""Capture actual final feature views from an owned local process, without fixtures."""
import pathlib
import socket
import subprocess
import time
import urllib.request

root = pathlib.Path(__file__).resolve().parents[2]
with socket.socket() as probe:
    probe.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    probe.bind(('127.0.0.1', 8774))
server = subprocess.Popen([str(root/'.venv/bin/python'), '-m', 'uvicorn', 'services.api.main:app', '--host', '127.0.0.1', '--port', '8774', '--no-access-log'], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(80):
        try:
            urllib.request.urlopen('http://127.0.0.1:8774/healthz', timeout=1).close()
            break
        except OSError:
            time.sleep(.25)
    subprocess.run(['node','reports/phase91d/result_capture.mjs'],cwd=root,check=True)
    print('Actual submitted-context and menu captures saved.')
finally:
    server.terminate()
    server.wait(timeout=8)
