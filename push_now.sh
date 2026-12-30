#!/bin/bash
# 推送 foreign-site 到 GitHub (credential.helper 内联 + HTTP/1.1 + 重试)
# token 从 workspace 根目录 .gh_token.env 读取 (export GH_TOKEN=***
set -u
SITE="C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site"
TOKFILE="C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/.gh_token.env"
cd "$SITE" || exit 1

# 载入 token (不打印)
# shellcheck disable=SC1090
source "$TOKFILE"
if [ -z "${GH_TOKEN:-}" ]; then echo "ERR: GH_TOKEN 为空"; exit 2; fi
export GH_TOKEN

# 配置凭证 helper (内联 shell 函数) + HTTP/1.1 (规避节点抖动)
git config credential.helper '!f(){ echo username=x-access-token; echo password=$GH_TOKEN; }; f'
git config http.version HTTP/1.1
git config http.postBuffer 524288000

echo "== 开始推送 origin HEAD (最多5次重试) =="
for i in 1 2 3 4 5; do
  if git push origin HEAD 2>&1; then
    echo "PUSH_OK attempt=$i"
    exit 0
  fi
  echo "-- attempt=$i 失败, 3秒后重试 --"
  sleep 3
done
echo "PUSH_FAILED after 5 attempts"
exit 1