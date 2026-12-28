# Flujo 01: 5 solicitudes ficticias. Requiere la clave de Gemini conectada en n8n.
$url = 'http://127.0.0.1:5678/webhook/reforma'
$base = [guid]::NewGuid().ToString('N').Substring(0,8)
$casos = @(
  @{ id = 1; tel = '+34 600 000 011'; espera = 'registrada';      potencial = 'alto';    msg = 'Quiero una reforma integral de mi piso en Benidorm, presupuesto 30000 euros, para marzo' },
  @{ id = 2; tel = '+34 600 000 012'; espera = 'registrada';      potencial = 'medio';   msg = 'Reforma de baño en Villajoyosa, tengo unos 7000 euros' },
  @{ id = 3; tel = '+34 600 000 013'; espera = 'registrada';      potencial = 'bajo';    msg = 'Pintar una habitación en Sella, 600 euros como mucho' },
  @{ id = 4; tel = '+34 600 000 014'; espera = 'revision_manual'; potencial = 'revisar'; msg = 'Hola, quería información' },
  @{ id = 1; tel = '+34 600 000 011'; espera = 'duplicada';       potencial = $null;     msg = 'Quiero una reforma integral de mi piso en Benidorm, presupuesto 30000 euros, para marzo' }
)
$fallos = 0
foreach ($c in $casos) {
  $body = @{ id = "$base-$($c.id)"; nombre = "Cliente $($c.id)"; telefono = $c.tel; mensaje = $c.msg } | ConvertTo-Json
  $r = Invoke-RestMethod -Method Post -Uri $url -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 120
  $ok = $r.estado -eq $c.espera -and $r.potencial -eq $c.potencial
  if (-not $ok) { $fallos++ }
  "{0}  esperado={1}/{2}  recibido={3}" -f ($(if ($ok) {'OK '} else {'MAL'})), $c.espera, $c.potencial, ($r | ConvertTo-Json -Compress -Depth 5)
}
"fallos: $fallos"
exit $fallos
