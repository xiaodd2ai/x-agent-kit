#!/usr/bin/env bash
# 生成一篇草稿骨架。
# 用法：scripts/new-post.sh <slug> <pillar> [type] [origin]
#   slug    英文小写连字符，如 ai-review-rule
#   pillar  account.yml 里的支柱 id
#   type    single | thread | article | quote   （默认 single）
#   origin  radar | history | idea               （默认 idea）
set -euo pipefail

if [ $# -lt 2 ]; then
  echo "用法: $0 <slug> <pillar> [type] [origin]" >&2
  exit 1
fi

slug="$1"; pillar="$2"; type="${3:-single}"; origin="${4:-idea}"
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
file="$root/content/drafts/$(date +%F)-$slug.md"

if [ -e "$file" ]; then
  echo "已存在: $file" >&2
  exit 1
fi

cat > "$file" <<TPL
---
pillar: $pillar
type: $type
status: draft
origin: $origin
term:
drafted_by: ai
hook:
media:
url:
published:
---

<!--
事实来源：
一手动作：
-->

TPL

echo "$file"
