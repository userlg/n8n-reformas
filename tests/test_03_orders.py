"""Flow 03: stops the destination, restarts n8n and checks that no order is lost.

The "destination" is a local server that this script starts and stops. Results are compared
with what the destination received, not with what n8n says.
"""
import json
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

N8N = "http://127.0.0.1:5678"
received = Counter()
failures = []


class Destination(BaseHTTPRequestHandler):
    def do_POST(self):
        order = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if order["order_id"].startswith("fail"):
            self.send_response(500)
        else:
            received[order["order_id"]] += 1
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def log_message(self, *args):
        pass


def start_server():
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Destination)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def stop_server(server):
    server.shutdown()
    server.server_close()


def post(path, data):
    request = urllib.request.Request(f"{N8N}/webhook/{path}", json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as r:
        return json.load(r)


def send_order(order_id):
    return post("order", {"order_id": order_id, "customer": "Cliente ficticio", "details": "Pedido de azulejos"})


def check(name, condition, detail=""):
    print("OK  " if condition else "FAIL", name, detail)
    if not condition:
        failures.append(name)


def wait_for(condition, seconds=120):
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            if condition():
                return True
        except (urllib.error.URLError, ConnectionError):
            pass
        time.sleep(5)
    return False


def error_alerts():
    js = ('const {DatabaseSync}=require("node:sqlite");'
          'const db=new DatabaseSync("/home/node/.n8n/database.sqlite",{readOnly:true});'
          'console.log(db.prepare("select count(*) c from execution_entity where workflowId=? and status=?")'
          '.get("errors03alert","success").c)')
    r = subprocess.run(["docker", "exec", "-u", "node", "n8n-reformas", "node", "-e", js], capture_output=True, text=True, check=True)
    return int(r.stdout.strip().splitlines()[-1])


def main():
    t = uuid.uuid4().hex[:6]
    a, b, c, f = f"A-{t}", f"B-{t}", f"C-{t}", f"fail-{t}"

    server = start_server()
    r = send_order(a)
    check("destination up: delivered", r["status"] == "delivered" and received[a] == 1, r)
    stop_server(server)

    for order_id in (b, c):
        r = send_order(order_id)
        check("destination down: stays pending", r["status"] == "pending", r)

    subprocess.run(["docker", "restart", "n8n-reformas"], capture_output=True, check=True)
    check("n8n restarted", wait_for(lambda: urllib.request.urlopen(f"{N8N}/healthz/readiness", timeout=3).status == 200))
    time.sleep(10)

    server = start_server()
    post("retry", {})
    check("destination back: B and C delivered", wait_for(lambda: received[b] and received[c]), dict(received))
    time.sleep(8)
    r = send_order(b)
    check("repeated: not sent again", r.get("current_status") == "delivered" and received[b] == 1 and received[c] == 1, r)

    before = error_alerts()
    r = send_order(f)
    check("failing destination: pending", r["status"] == "pending", r)

    def exhausted():
        if send_order(f).get("current_status") == "failed":
            return True
        post("retry", {})
        return False

    check("after 3 retries: failed", wait_for(exhausted, 180))
    check("error alert ran once", wait_for(lambda: error_alerts() == before + 1, 60), f"{before} -> {error_alerts()}")

    r = post("order", {"customer": "Sin id"})
    check("without order_id: rejected", r["status"] == "rejected", r)

    stop_server(server)
    print("failures:", len(failures))
    return len(failures)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
