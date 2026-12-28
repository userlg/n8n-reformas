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

URL = "http://127.0.0.1:5678/webhook/factura"
CARPETA = pathlib.Path(__file__).parent / "facturas"
LINEAS = [("Azulejos (m2)", 20, 18.50), ("Mano de obra (horas)", 16, 25.00), ("Grifería", 1, 130.00)]


def factura(numero, error_total=0.0, iva_cobrado=None):
    base = sum(c * p for _, c, p in LINEAS)
    iva = round(base * 0.21, 2) if iva_cobrado is None else iva_cobrado
    total = round(base + iva + error_total, 2)
    texto = ["Suministros Ejemplo S.L.  (factura ficticia)", f"Factura: {numero}", "Fecha: 2026-12-15", ""]
    texto += [f"{n}   cantidad {c}   precio {p:.2f} EUR   importe {c * p:.2f} EUR" for n, c, p in LINEAS]
    texto += ["", f"Base imponible: {base:.2f} EUR", f"IVA 21%: {iva:.2f} EUR", f"TOTAL: {total:.2f} EUR"]
    doc = fitz.open()
    pagina = doc.new_page()
    pagina.insert_text((50, 70), "\n".join(texto), fontsize=11)
    return doc.tobytes()


def escaneada(pdf):
    """Convierte el PDF en una imagen, sin texto seleccionable."""
    pix = fitz.open("pdf", pdf)[0].get_pixmap(dpi=110)
    doc = fitz.open()
    pagina = doc.new_page()
    pagina.insert_image(pagina.rect, pixmap=pix)
    return doc.tobytes(deflate=True)


def enviar(pdf):
    cuerpo = json.dumps({"archivo_base64": base64.b64encode(pdf).decode()}).encode()
    pedido = urllib.request.Request(URL, cuerpo, {"Content-Type": "application/json"})
    with urllib.request.urlopen(pedido, timeout=180) as r:
        return json.load(r)


def main():
    tanda = uuid.uuid4().hex[:6]
    correcta = factura(f"F-{tanda}-1")
    casos = [
        ("correcta", correcta, "aceptada", None),
        ("total_mal", factura(f"F-{tanda}-2", error_total=100), "revision_manual", "total"),
        ("iva_mal", factura(f"F-{tanda}-3", iva_cobrado=90.00), "revision_manual", "iva"),
        ("repetida", correcta, "duplicada", None),
        ("escaneada", escaneada(factura(f"F-{tanda}-4")), "aceptada", None),
        ("no_es_pdf", b"hola", "rechazada", None),
    ]
    CARPETA.mkdir(exist_ok=True)
    fallos = 0
    for nombre, pdf, estado, motivo in casos:
        if pdf.startswith(b"%PDF"):
            (CARPETA / f"{nombre}.pdf").write_bytes(pdf)
        r = enviar(pdf)
        ok = r.get("estado") == estado and (motivo is None or motivo in r.get("problemas", []))
        fallos += not ok
        print("OK " if ok else "MAL", nombre, "esperado", estado, "->", json.dumps(r, ensure_ascii=False))
    print("fallos:", fallos)
    return fallos


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
