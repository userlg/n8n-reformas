# n8n-reformas

Automatizaciones en n8n pensadas para una empresa de reformas. **Prototipo de práctica, con datos ficticios, hecho con apoyo de IA.**

| Flujo | Qué resuelve |
|---|---|
| 01 - Solicitud | Gemini extrae los datos del mensaje de un cliente, reglas en código deciden el potencial y ventas recibe un aviso por Telegram |
| 02 - Factura PDF | Gemini transcribe la factura y el código comprueba líneas, base, IVA y total |
| 03 - Fallos | El pedido se guarda antes de enviarse, se reintenta y avisa si no llega |

![Flujo 01 en el editor de n8n](evidencias/14-flujo01-resumen.png)

![Flujo 02 con una ejecución completada](evidencias/06-flujo02-ejecucion-completa.jpg)

Stack: n8n 3.7.6 en Docker, API de Gemini, Telegram, Python y PowerShell para las pruebas.

## Arrancar

    docker compose up -d

Abre http://localhost:5678 (solo accesible desde este equipo). La zona horaria es UTC; para cambiarla, define `N8N_TZ` en un archivo `.env`.

Importar y publicar un flujo:

    docker cp flujos/00-recibir-solicitud.json n8n-reformas:/tmp/f.json
    docker exec -u node n8n-reformas n8n import:workflow --input=/tmp/f.json
    docker exec -u node n8n-reformas n8n publish:workflow --id=solicitud00basica
    docker restart n8n-reformas

## 00 - Recibir solicitud

`POST /webhook/solicitud` con `id`, `nombre`, `telefono` y `mensaje`.

- Si falta un campo: `rechazada`.
- Si el `id` ya existe: `duplicada`.
- Si no: `guardada`.

Probar: `pwsh pruebas/probar-00.ps1`

Límite: guarda en la memoria interna del flujo (static data). Sirve para practicar; el flujo 01 usará una hoja de cálculo como CRM.

## 01 - Solicitud con Gemini

`POST /webhook/reforma`. Guarda el mensaje, descarta repetidos, Gemini extrae tipo, zona, plazo y presupuesto, y reglas fijas deciden el potencial (>= 20000 alto, >= 5000 medio, menos bajo). El CRM se busca por teléfono. Si la IA falla o faltan datos: `revision_manual`.

Requiere una credencial "Google Gemini(PaLM) Api" creada dentro de n8n (la clave no está en este repo).

Probar: `pwsh pruebas/probar-01.ps1`

Aviso a ventas por Telegram: requiere una credencial "Telegram API" creada en n8n y poner el chat id en el nodo `Avisar a ventas`. La respuesta incluye `aviso: enviado` o `fallido`; si Telegram falla, la solicitud queda registrada igual.

Pendiente: hoja de cálculo como CRM. Ahora el CRM vive en la memoria del flujo.

## Flujo 02: factura PDF con Gemini

`POST /webhook/factura` con `{"archivo_base64": "..."}`. Gemini transcribe la factura y el código comprueba líneas, base, IVA y total. Resultados: `aceptada`, `revision_manual` (con la lista de problemas), `duplicada` (mismo proveedor y número) o `rechazada` (no es un PDF o supera 5 MB). Tras importar el flujo hay que asignar la credencial de Gemini.

Prueba (requiere `pip install pymupdf`): `python pruebas/probar-02.py`, 6 casos con facturas ficticias, incluidas una escaneada y dos con errores. `python pruebas/probar-vencimiento.py` comprueba que se extrae la fecha de vencimiento.

Límites: datos ficticios de formato sencillo; las facturas aceptadas se guardan en la memoria del flujo.

## Flujo 03: que nada se pierda cuando algo falla

Tres flujos:

- `03a` recibe `POST /webhook/pedido` (`pedido_id`, `cliente`, `detalle`), guarda la fila como `pendiente` en la tabla `envios` **antes** de enviar y la marca `entregada` si el destino responde. Un `pedido_id` repetido no se reenvía.
- `03b` reintenta las pendientes cada minuto (o con `POST /webhook/reintentar`). Tras 3 reintentos fallidos marca `fallida` y hace fallar la ejecución.
- `03c` es el flujo de error de los otros dos: avisa por Telegram.

Prueba: `python pruebas/probar-03.py`. Levanta un destino local en el puerto 8765, lo apaga, **reinicia el contenedor de n8n** y compara con lo que el destino recibió. Salida en `evidencias/09-prueba-flujo03.txt`.

Límites: el destino es simulado. Si el destino recibe el pedido pero la respuesta se pierde, se reenvía, así que debe ignorar ids repetidos. Dos reintentos simultáneos pueden enviar un pedido dos veces.

Los flujos 01 y 02 guardan datos en la memoria del flujo, que no es una cola duradera; la tabla se usa solo en el 03.

## Evidencias

Capturas y salida de pruebas en `evidencias/`, con datos ficticios.
