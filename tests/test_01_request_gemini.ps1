# Flujo 01: 5 solicitudes ficticias. Requiere la clave de Gemini conectada en n8n.
$url = 'http://127.0.0.1:5678/webhook/renovation'
$base = [guid]::NewGuid().ToString('N').Substring(0,8)
$cases = @(
  @{ id = 1; phone = '+34 600 000 011'; expected = 'registered';    potential = 'high';   message = 'Quiero una reforma integral de mi piso en Benidorm, presupuesto 30000 euros, para marzo' },
  @{ id = 2; phone = '+34 600 000 012'; expected = 'registered';    potential = 'medium'; message = 'Reforma de baño en Villajoyosa, tengo unos 7000 euros' },
  @{ id = 3; phone = '+34 600 000 013'; expected = 'registered';    potential = 'low';    message = 'Pintar una habitación en Sella, 600 euros como mucho' },
  @{ id = 4; phone = '+34 600 000 014'; expected = 'manual_review'; potential = 'review'; message = 'Hola, quería información' },
  @{ id = 1; phone = '+34 600 000 011'; expected = 'duplicate';     potential = $null;    message = 'Quiero una reforma integral de mi piso en Benidorm, presupuesto 30000 euros, para marzo' }
)
$failures = 0
foreach ($case in $cases) {
  $body = @{ id = "$base-$($case.id)"; name = "Cliente $($case.id)"; phone = $case.phone; message = $case.message } | ConvertTo-Json
  $r = Invoke-RestMethod -Method Post -Uri $url -ContentType 'application/json; charset=utf-8' -Body $body -TimeoutSec 120
  $ok = $r.status -eq $case.expected -and $r.potential -eq $case.potential
  if (-not $ok) { $failures++ }
  "{0}  expected={1}/{2}  received={3}" -f ($(if ($ok) {'OK  '} else {'FAIL'})), $case.expected, $case.potential, ($r | ConvertTo-Json -Compress -Depth 5)
}
"failures: $failures"
exit $failures
