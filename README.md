# n8n-reformas

Automatizaciones en n8n pensadas para una empresa de reformas. **Prototipo de práctica, con datos ficticios, hecho con apoyo de IA.**

**Página del proyecto, con capturas y configuración:** https://userlg.github.io/n8n-reformas/

| Flujo | Qué resuelve |
|---|---|
| 01 - Solicitud | Gemini extrae los datos del mensaje de un cliente, reglas en código deciden el potencial y ventas recibe un aviso por Telegram |
| 02 - Factura PDF | Gemini transcribe la factura y el código comprueba líneas, base, IVA y total |
| 03 - Fallos | El pedido se guarda antes de enviarse, se reintenta y avisa si no llega |

![Flujo 01 en el editor de n8n](evidence/14-flow01-overview.png)

![Flujo 02 con una ejecución completada](evidence/06-flow02-full-run.jpg)

Stack: n8n 3.7.6 en Docker, API de Gemini, Telegram, Python y PowerShell para las pruebas.

El código, las rutas y los nombres de flujos y nodos están en inglés; los prompts, los mensajes a ventas y esta documentación, en español.

## Arrancar

    docker compose up -d

Abre http://localhost:5678 (solo accesible desde este equipo). La zona horaria es UTC; para cambiarla, define `N8N_TZ` en un archivo `.env`.

Importar y publicar un flujo:

    docker cp workflows/00-receive-request.json n8n-reformas:/tmp/f.json
    docker exec -u node n8n-reformas n8n import:workflow --input=/tmp/f.json
    docker exec -u node n8n-reformas n8n publish:workflow --id=request00basic
    docker restart n8n-reformas

## 00 - Receive request

`POST /webhook/request` con `id`, `name`, `phone` y `message`.

- Si falta un campo: `rejected`.
- Si el `id` ya existe: `duplicate`.
- Si no: `stored`.

Probar: `pwsh tests/test_00_request.ps1`

Límite: guarda en la memoria interna del flujo (static data). Sirve para practicar; el flujo 01 usará una hoja de cálculo como CRM.

## 01 - Request with Gemini

`POST /webhook/renovation`. Guarda el mensaje, descarta repetidos, Gemini extrae tipo, zona, plazo y presupuesto, y reglas fijas deciden el potencial (>= 20000 `high`, >= 5000 `medium`, menos `low`). El CRM se busca por teléfono. Si la IA falla o faltan datos: `manual_review`.

Requiere una credencial "Google Gemini(PaLM) Api" creada dentro de n8n (la clave no está en este repo).

Probar: `pwsh tests/test_01_request_gemini.ps1`

Aviso a ventas por Telegram: requiere una credencial "Telegram API" creada en n8n y poner el chat id en el nodo `Notify sales`. La respuesta incluye `alert: sent` o `failed`; si Telegram falla, la solicitud queda registrada igual.

Pendiente: hoja de cálculo como CRM. Ahora el CRM vive en la memoria del flujo.

## 02 - PDF invoice with Gemini

`POST /webhook/invoice` con `{"file_base64": "..."}`. Gemini transcribe la factura y el código comprueba líneas, base, IVA y total. Resultados: `accepted`, `manual_review` (con la lista `issues`), `duplicate` (mismo proveedor y número, sin contar el texto entre paréntesis) o `rejected` (no es un PDF o supera 5 MB). Tras importar el flujo hay que asignar la credencial de Gemini.

Prueba (requiere `pip install pymupdf`): `python tests/test_02_invoice.py`, 6 casos con facturas ficticias, incluidas una escaneada y dos con errores. `python tests/test_02_due_date.py` comprueba que se extrae la fecha de vencimiento.

Límites: datos ficticios de formato sencillo; las facturas aceptadas se guardan en la memoria del flujo.

## 03 - Que nada se pierda cuando algo falla

Tres flujos:

- `03a` recibe `POST /webhook/order` (`order_id`, `customer`, `details`), guarda la fila como `pending` en la tabla `shipments` **antes** de enviar y la marca `delivered` si el destino responde. Un `order_id` repetido no se reenvía.
- `03b` reintenta las pendientes cada minuto (o con `POST /webhook/retry`). Tras 3 reintentos fallidos marca `failed` y hace fallar la ejecución.
- `03c` es el flujo de error de los otros dos: avisa por Telegram.

Prueba: `python tests/test_03_orders.py`. Levanta un destino local en el puerto 8765, lo apaga, **reinicia el contenedor de n8n** y compara con lo que el destino recibió. Salida en `evidence/09-test-flow03.txt`.

Límites: el destino es simulado. Si el destino recibe el pedido pero la respuesta se pierde, se reenvía, así que debe ignorar ids repetidos. Dos reintentos simultáneos pueden enviar un pedido dos veces.

Los flujos 01 y 02 guardan datos en la memoria del flujo, que no es una cola duradera; la tabla se usa solo en el 03.

## Capturas

<details>
<summary>Flujo 01 - Solicitud</summary>

**Editor**

![Editor](evidence/02-flow01-editor.jpg)

**Ejecución completa**

![Ejecución completa](evidence/03-flow01-full-run.jpg)

**Mensaje repetido: no se procesa**

![Mensaje repetido: no se procesa](evidence/04-flow01-duplicate.jpg)

**Avisos a ventas en Telegram**

![Avisos a ventas en Telegram](evidence/01-telegram-alerts.png)

</details>

<details>
<summary>Flujo 02 - Factura PDF</summary>

**Editor**

![Editor](evidence/05-flow02-editor.jpg)

**Archivo rechazado por no ser PDF**

![Archivo rechazado por no ser PDF](evidence/07-flow02-rejection.jpg)

**Total incorrecto detectado**

![Total incorrecto detectado](evidence/08-flow02-error-detected.jpg)

</details>

<details>
<summary>Flujo 03 - Fallos</summary>

**03a: recibir y enviar**

![03a: recibir y enviar](evidence/10-flow03a-editor.jpg)

**03b: reintentos**

![03b: reintentos](evidence/11-flow03b-editor.jpg)

**Tabla de pedidos**

![Tabla de pedidos](evidence/12-flow03-shipments-table.jpg)

**03c: aviso de error ejecutado**

![03c: aviso de error ejecutado](evidence/13-flow03c-alert.jpg)

</details>

## Evidencias

Capturas y salida de pruebas en `evidence/`, con datos ficticios.
