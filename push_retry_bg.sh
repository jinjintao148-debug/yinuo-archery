#!/bin/bash
# 后台推送重试:网络恢复后自动推送 5c7563b 并验证生产博客 URL, 最长 3 小时
set -u
SITE="C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site"
LOG="$SITE/data/push_retry.log"
cd "$SITE" || exit 1
mkdir -p data

# 载入 token (credential helper 依赖 $GH_TOKEN)
source "C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/.gh_token.env" 2>/dev/null || true
if [ -z "${GH_TOKEN:-}" ]; then echo "[$(date '+%F %T')] ERR: GH_TOKEN 为空" >> "$LOG"; exit 2; fi
export GH_TOKEN

echo "[$(date '+%F %T')] 推送重试开始" >> "$LOG"
for i in $(seq 1 90); do
  if git push origin HEAD >> "$LOG" 2>&1; then
    echo "[$(date '+%F %T')] PUSH_OK attempt=$i" >> "$LOG"
    # 推送成功后验证生产博客文章(网络应已恢复)
    code=$(curl -s -o /dev/null -w "%{http_code}" --max-time 25 "https://yinuo-archery-production.up.railway.app/blog/archery-oem-sourcing-guide-2027.html" || echo 000)
    echo "[$(date '+%F %T')] 生产博客文章验证: $code" >> "$LOG"
    echo "DONE push=ok blog=$code" >> "$LOG"
    exit 0
  fi
  echo "[$(date '+%F %T')] attempt=$i 失败, 120s 后重试" >> "$LOG"
  sleep 120
done
echo "[$(date '+%F %T')] 90 次尝试后仍失败(3小时), 需人工检查网络" >> "$LOG"
echo "DONE push=failed" >> "$LOG"
exit 1