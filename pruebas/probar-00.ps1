# Prueba el flujo 00 contra http://127.0.0.1:5678 (datos ficticios)
$url = 'http://127.0.0.1:5678/webhook/solicitud'
$base = [guid]::NewGuid().ToString('N').Substring(0,8)
$casos = @(
  @{ espera = 'guardada';  body = @{ id = "$base-1"; nombre = 'Ana Ejemplo'; telefono = '+34 600 000 001'; mensaje = 'Quiero reformar el baño' } },
  @{ espera = 'duplicada'; body = @{ id = "$base-1"; nombre = 'Ana Ejemplo'; telefono = '+34 600 000 001'; mensaje = 'Quiero reformar el baño' } },
  @{ espera = 'rechazada'; body = @{ id = "$base-2"; nombre = 'Sin Teléfono'; mensaje = 'Hola' } }
)
$fallos = 0
foreach ($c in $casos) {
  $r = Invoke-RestMethod -Method Post -Uri $url -ContentType 'application/json; charset=utf-8' -Body ($c.body | ConvertTo-Json)
  $ok = $r.estado -eq $c.espera
  if (-not $ok) { $fallos++ }
  "{0}  esperado={1}  recibido={2}" -f ($(if ($ok) {'OK '} else {'MAL'})), $c.espera, ($r | ConvertTo-Json -Compress)
}
"fallos: $fallos"
exit $fallos
