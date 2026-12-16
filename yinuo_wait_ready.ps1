$site = $false; $dash = $false
for ($i = 0; $i -lt 24; $i++) {
  Start-Sleep -Milliseconds 500
  if (-not $site) { try { if ((Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 'http://127.0.0.1:8000/').StatusCode) { $site = $true; Write-Host '[网站 8000] 就绪' } } catch {} }
  if (-not $dash) { try { if ((Invoke-WebRequest -UseBasicParsing -TimeoutSec 1 'http://127.0.0.1:8011/').StatusCode) { $dash = $true; Write-Host '[大屏 8011] 就绪' } } catch {} }
  if ($site -and $dash) { break }
}
if (-not $site) { Write-Host '[网站 8000] 12秒未就绪, 稍后手动刷新页面即可' }
if (-not $dash) { Write-Host '[大屏 8011] 12秒未就绪, 稍后手动刷新页面即可' }
Write-Host 'READY'
