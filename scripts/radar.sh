#!/usr/bin/env bash
# 在本机跑一次新词雷达（zhuyansen/new-term-radar），报告写进 radar/reports/。
#
#   scripts/radar.sh                  免费档：不带任何 API key，只读 Hugging Face、GitHub 和公开上架列表
#   RADAR_TIER=paid scripts/radar.sh  付费档：用环境里的 GLASSER_API_KEY / AISA_API_KEY，会花钱
#   scripts/radar.sh --force          今天已经跑过也再跑一次（只会报出两次之间的变化）
#
# 雷达版本钉在 radar/VERSION，配置在 radar/config.json，快照在 radar/state/（不入库）。
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root/radar"

version="$(tr -d '[:space:]' < VERSION)"
day="$(date +%F)"
out="reports/$day.md"

if [ -f "$out" ] && [ "${1:-}" != "--force" ]; then
  echo "今天的报告已经有了：radar/$out"
  exit 0
fi
if ! command -v uvx >/dev/null 2>&1; then
  echo "需要先装 uv：https://docs.astral.sh/uv/" >&2
  exit 1
fi

mkdir -p reports state
run=(uvx "new-term-radar==$version" daily --config config.json --state state --out "$out")

if [ "${RADAR_TIER:-free}" = "paid" ]; then
  "${run[@]}" 2>&1 | tee "reports/$day.log"
else
  # 免费档把 key 从环境里拿掉，定时任务不会因为机器上碰巧有 key 而花钱。
  # 注意：用 `aisa login` 登录过的话 key 存在 ~/.aisa，这里拿不掉。
  env -u GLASSER_API_KEY -u AISA_API_KEY -u GOANYAPI_API_KEY -u TRUSTMRR_API_KEY \
      -u RADAR_LLM_API_KEY -u RADAR_LLM_BASE_URL \
      "${run[@]}" 2>&1 | tee "reports/$day.log"
fi

echo "报告：radar/$out"
