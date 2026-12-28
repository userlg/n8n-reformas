# Prueba el flujo 00 contra http://127.0.0.1:5678 (datos ficticios)
$url = 'http://127.0.0.1:5678/webhook/request'
$base = [guid]::NewGuid().ToString('N').Substring(0,8)
$cases = @(
  @{ expected = 'stored';    body = @{ id = "$base-1"; name = 'Ana Ejemplo'; phone = '+34 600 000 001'; message = 'Quiero reformar el baño' } },
  @{ expected = 'duplicate'; body = @{ id = "$base-1"; name = 'Ana Ejemplo'; phone = '+34 600 000 001'; message = 'Quiero reformar el baño' } },
  @{ expected = 'rejected';  body = @{ id = "$base-2"; name = 'Sin Teléfono'; message = 'Hola' } }
)
$failures = 0
foreach ($case in $cases) {
  $r = Invoke-RestMethod -Method Post -Uri $url -ContentType 'application/json; charset=utf-8' -Body ($case.body | ConvertTo-Json)
  $ok = $r.status -eq $case.expected
  if (-not $ok) { $failures++ }
  "{0}  expected={1}  received={2}" -f ($(if ($ok) {'OK  '} else {'FAIL'})), $case.expected, ($r | ConvertTo-Json -Compress)
}
"failures: $failures"
exit $failures
