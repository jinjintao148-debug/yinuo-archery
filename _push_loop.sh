cd "C:/Users/Lenovo/.nxnosv5-staff/1c87e9980/workspace/foreign-site" || exit 1
export GIT_HTTP_LOW_SPEED_LIMIT=500000
export GIT_HTTP_LOW_SPEED_TIME=60
for i in 1 2 3 4 5 6 7 8; do
  echo "=== push attempt $i $(date +%H:%M:%S) ==="
  if git -c http.lowSpeedLimit=500000 -c http.lowSpeedTime=60 push origin main 2>&1; then
    echo "PUSH_OK"
    break
  fi
  echo "retry in 180s..."
  sleep 180
done
echo "loop done $(date +%H:%M:%S)"
