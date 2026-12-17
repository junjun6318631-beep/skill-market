#!/usr/bin/env bash
# 제출 때 첨부한 원본 파일을 originals/issue-<번호>/ 에 그대로 보관하고,
# 그 제출로 올라간 항목들의 meta.json 에 "originals" 목록을 적습니다. (사이트 카드의 "원본 파일" 링크)
# 사용: save-originals.sh <이슈 번호> <첨부 파일 폴더> <커밋>
set -euo pipefail
issue=$1; files=$2; commit=$3
dest="originals/issue-$issue"
mapfile -t metas < <(git -c core.quotepath=false diff-tree --no-commit-id --name-only -r "$commit" -- catalog | grep '/meta\.json$' || true)
if [ ${#metas[@]} -eq 0 ]; then echo "이 제출로 올라간 항목(meta.json)이 없음"; exit 0; fi
list=()
for f in "$files"/*; do
  [ -f "$f" ] || continue
  mkdir -p "$dest"
  cp "$f" "$dest/"
  list+=("$dest/$(basename "$f")")
done
if [ ${#list[@]} -eq 0 ]; then echo "보관할 원본 파일 없음"; exit 0; fi
json=$(printf '%s\n' "${list[@]}" | jq -R . | jq -s .)
for m in "${metas[@]}"; do
  [ -f "$m" ] || continue
  tmp=$(mktemp)
  jq --argjson o "$json" '.originals=($o + ((.originals // []) - $o))' "$m" > "$tmp" && mv "$tmp" "$m"
  echo "원본 링크 추가: $m"
done
git add "$dest" "${metas[@]}"
