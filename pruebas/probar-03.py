"""Flujo 03: apaga el destino, reinicia n8n y comprueba que ningún pedido se pierde.

El "destino" es un servidor local que este script enciende y apaga. Se compara con lo que
el destino recibió, no con lo que n8n dice.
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
recibidos = Counter()
fallos = []


class Destino(BaseHTTPRequestHandler):
    def do_POST(self):
        pedido = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if pedido["pedido_id"].startswith("falla"):
            self.send_response(500)
        else:
            recibidos[pedido["pedido_id"]] += 1
            self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def log_message(self, *args):
        pass


def encender():
    servidor = ThreadingHTTPServer(("127.0.0.1", 8765), Destino)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor


def apagar(servidor):
    servidor.shutdown()
    servidor.server_close()


def post(ruta, datos):
    pedido = urllib.request.Request(f"{N8N}/webhook/{ruta}", json.dumps(datos).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return json.load(r)


def pedir(pid):
    return post("pedido", {"pedido_id": pid, "cliente": "Cliente ficticio", "detalle": "Pedido de azulejos"})


def comprobar(nombre, condicion, detalle=""):
    print("OK " if condicion else "MAL", nombre, detalle)
    if not condicion:
        fallos.append(nombre)


def esperar(condicion, segundos=120):
    fin = time.time() + segundos
    while time.time() < fin:
        try:
            if condicion():
                return True
        except (urllib.error.URLError, ConnectionError):
            pass
        time.sleep(5)
    return False


def avisos_de_error():
    js = ('const {DatabaseSync}=require("node:sqlite");'
          'const db=new DatabaseSync("/home/node/.n8n/database.sqlite",{readOnly:true});'
          'console.log(db.prepare("select count(*) c from execution_entity where workflowId=? and status=?")'
          '.get("errores03aviso","success").c)')
    r = subprocess.run(["docker", "exec", "-u", "node", "n8n-reformas", "node", "-e", js], capture_output=True, text=True, check=True)
    return int(r.stdout.strip().splitlines()[-1])


def main():
    t = uuid.uuid4().hex[:6]
    a, b, c, f = f"A-{t}", f"B-{t}", f"C-{t}", f"falla-{t}"

    servidor = encender()
    r = pedir(a)
    comprobar("destino encendido: entregada", r["estado"] == "entregada" and recibidos[a] == 1, r)
    apagar(servidor)

    for pid in (b, c):
        r = pedir(pid)
        comprobar("destino apagado: queda pendiente", r["estado"] == "pendiente", r)

    subprocess.run(["docker", "restart", "n8n-reformas"], capture_output=True, check=True)
    comprobar("n8n reiniciado", esperar(lambda: urllib.request.urlopen(f"{N8N}/healthz/readiness", timeout=3).status == 200))
    time.sleep(10)

    servidor = encender()
    post("reintentar", {})
    comprobar("destino de vuelta: B y C entregadas", esperar(lambda: recibidos[b] and recibidos[c]), dict(recibidos))
    time.sleep(8)
    r = pedir(b)
    comprobar("repetida: no se reenvía", r.get("situacion") == "entregada" and recibidos[b] == 1 and recibidos[c] == 1, r)

    antes = avisos_de_error()
    r = pedir(f)
    comprobar("destino que falla: pendiente", r["estado"] == "pendiente", r)

    def agotada():
        if pedir(f).get("situacion") == "fallida":
            return True
        post("reintentar", {})
        return False

    comprobar("tras 3 reintentos: fallida", esperar(agotada, 180))
    comprobar("aviso de error ejecutado una vez", esperar(lambda: avisos_de_error() == antes + 1, 60), f"{antes} -> {avisos_de_error()}")

    r = post("pedido", {"cliente": "Sin id"})
    comprobar("sin pedido_id: rechazada", r["estado"] == "rechazada", r)

    apagar(servidor)
    print("fallos:", len(fallos))
    return len(fallos)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
