"""Flujo 02: comprueba que se extrae la fecha de vencimiento."""
import sys
import uuid

import fitz

from test_02_invoice import build_invoice, send


def main():
    doc = fitz.open("pdf", build_invoice(f"V-{uuid.uuid4().hex[:6]}"))
    doc[0].insert_text((50, 260), "Fecha de vencimiento: 2027-01-15", fontsize=11)
    result = send(doc.tobytes())
    ok = result.get("status") == "accepted" and result.get("due_date") == "2027-01-15"
    print("OK  " if ok else "FAIL", result)
    return int(not ok)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
