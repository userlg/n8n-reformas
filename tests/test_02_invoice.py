"""Flujo 02: genera facturas ficticias en PDF, las envía y comprueba el resultado.

Requiere PyMuPDF y la credencial de Gemini conectada en n8n.
"""
import base64
import json
import pathlib
import sys
import urllib.request
import uuid

import fitz

URL = "http://127.0.0.1:5678/webhook/invoice"
FOLDER = pathlib.Path(__file__).parent / "invoices"
LINES = [("Azulejos (m2)", 20, 18.50), ("Mano de obra (horas)", 16, 25.00), ("Grifería", 1, 130.00)]


def build_invoice(number, total_error=0.0, charged_vat=None):
    subtotal = sum(q * p for _, q, p in LINES)
    vat = round(subtotal * 0.21, 2) if charged_vat is None else charged_vat
    total = round(subtotal + vat + total_error, 2)
    text = ["Suministros Ejemplo S.L.  (factura ficticia)", f"Factura: {number}", "Fecha: 2026-12-15", ""]
    text += [f"{n}   cantidad {q}   precio {p:.2f} EUR   importe {q * p:.2f} EUR" for n, q, p in LINES]
    text += ["", f"Base imponible: {subtotal:.2f} EUR", f"IVA 21%: {vat:.2f} EUR", f"TOTAL: {total:.2f} EUR"]
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 70), "\n".join(text), fontsize=11)
    return doc.tobytes()


def as_scanned(pdf):
    """Convierte el PDF en una imagen, sin texto seleccionable."""
    pix = fitz.open("pdf", pdf)[0].get_pixmap(dpi=110)
    doc = fitz.open()
    page = doc.new_page()
    page.insert_image(page.rect, pixmap=pix)
    return doc.tobytes(deflate=True)


def send(pdf):
    body = json.dumps({"file_base64": base64.b64encode(pdf).decode()}).encode()
    request = urllib.request.Request(URL, body, {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=180) as r:
        return json.load(r)


def main():
    batch = uuid.uuid4().hex[:6]
    correct = build_invoice(f"F-{batch}-1")
    cases = [
        ("correct", correct, "accepted", None),
        ("wrong_total", build_invoice(f"F-{batch}-2", total_error=100), "manual_review", "total"),
        ("wrong_vat", build_invoice(f"F-{batch}-3", charged_vat=90.00), "manual_review", "vat"),
        ("repeated", correct, "duplicate", None),
        ("scanned", as_scanned(build_invoice(f"F-{batch}-4")), "accepted", None),
        ("not_a_pdf", b"hola", "rejected", None),
    ]
    FOLDER.mkdir(exist_ok=True)
    failures = 0
    for name, pdf, status, issue in cases:
        if pdf.startswith(b"%PDF"):
            (FOLDER / f"{name}.pdf").write_bytes(pdf)
        r = send(pdf)
        ok = r.get("status") == status and (issue is None or issue in r.get("issues", []))
        failures += not ok
        print("OK  " if ok else "FAIL", name, "expected", status, "->", json.dumps(r, ensure_ascii=False))
    print("failures:", failures)
    return failures


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
