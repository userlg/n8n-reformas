"""Práctica 2: envía una factura ficticia con fecha de vencimiento al flujo 02."""
import importlib.util
import pathlib
import sys
import uuid

import fitz

spec = importlib.util.spec_from_file_location("p02", pathlib.Path(__file__).parent / "probar-02.py")
p02 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p02)

doc = fitz.open("pdf", p02.factura(f"V-{uuid.uuid4().hex[:6]}"))
doc[0].insert_text((50, 260), "Fecha de vencimiento: 2027-01-15", fontsize=11)
sys.stdout.reconfigure(encoding="utf-8")
print(p02.enviar(doc.tobytes()))
