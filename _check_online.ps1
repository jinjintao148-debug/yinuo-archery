$ErrorActionPreference = "Stop"
# 1) 拉线上 index.html
curl -s --max-time 20 "https://yinuo-archery-production.up.railway.app/index.html" -o "$env:TEMP\online_index.html"
Write-Host "线上 index.html 大小: $((Get-Item $env:TEMP\online_index.html).Length) 字节"
Write-Host "含 trust-strip (新信任条): $((Select-String -Path $env:TEMP\online_index.html -Pattern 'trust-strip' -AllMatches).Matches.Count)"
Write-Host "含 Factory Direct (新标语): $((Select-String -Path $env:TEMP\online_index.html -Pattern 'Factory Direct' -AllMatches).Matches.Count)"

# 2) 查 HTML / JS / CSS 的缓存响应头
Write-Host "--- index.html 响应头 ---"
curl -sI --max-time 20 "https://yinuo-archery-production.up.railway.app/index.html" | Select-String -Pattern "cache|etag|last-modified|expires" -CaseSensitive:$false
Write-Host "--- main.js 响应头 ---"
curl -sI --max-time 20 "https://yinuo-archery-production.up.railway.app/assets/js/main.js" | Select-String -Pattern "cache|etag|last-modified|expires" -CaseSensitive:$false
Write-Host "--- style.css 响应头 ---"
curl -sI --max-time 20 "https://yinuo-archery-production.up.railway.app/assets/css/style.css" | Select-String -Pattern "cache|etag|last-modified|expires" -CaseSensitive:$false
