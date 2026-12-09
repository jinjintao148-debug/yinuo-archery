cd "C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site" || exit 1
for i in 1 2 3 4 5 6 7 8; do
  echo "=== fetch attempt $i $(date +%H:%M:%S) ==="
  if git -c http.lowSpeedLimit=500000 -c http.lowSpeedTime=45 fetch origin 2>&1; then
    echo "FETCH_OK"
    echo "--- 分歧 (左=远程独有, 右=本地独有) ---"
    git rev-list --left-right --count origin/main...main 2>&1
    echo "--- 远程独有的提交 ---"
    git log --oneline main..origin/main 2>&1 | head -20
    echo "--- 本地独有的提交数 ---"
    git rev-list --count origin/main..main 2>&1
    echo "--- 远程改动涉及的文件(相对本地) ---"
    git diff --stat main...origin/main 2>&1 | tail -25
    echo "DIAG_DONE"
    break
  fi
  echo "network still down, retry in 180s..."
  sleep 180
done
echo "monitor done $(date +%H:%M:%S)"
