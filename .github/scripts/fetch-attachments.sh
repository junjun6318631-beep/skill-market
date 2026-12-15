#!/usr/bin/env bash
# 제출 글(이슈)의 본문·댓글을 OUT/issue.md 로 저장하고, 첨부 파일을 OUT/files/ 에 원래 이름 그대로 내려받습니다.
# 사용: fetch-attachments.sh <이슈 번호> <저장 폴더>
set -uo pipefail
issue=$1; out=$2
mkdir -p "$out/files"
{
  echo "# 제출 글 #$issue"
  gh api "repos/$GITHUB_REPOSITORY/issues/$issue" --jq '"제목: " + .title + "\n작성자: " + .user.login + "\n\n" + .body'
  echo
  echo "# 댓글 (오래된 순)"
  gh api "repos/$GITHUB_REPOSITORY/issues/$issue/comments?per_page=100" \
    --jq '.[] | "\n---\n작성자: " + .user.login + " (" + .created_at + ")\n\n" + .body'
} > "$out/issue.md"
grep -oE 'https://github\.com/user-attachments/(files|assets)/[A-Za-z0-9_./%-]+' "$out/issue.md" \
  | sort -u | head -n 10 | while read -r url; do
    # 원래 파일 이름 살리기 (한글 등 %인코딩 풀기, 경로 문자 제거)
    name=$(python3 -I -c 'import sys,os,urllib.parse;n=os.path.basename(urllib.parse.unquote(sys.argv[1]));print(n.replace("/","").replace("\\","").lstrip("."))' "$url")
    [ -n "$name" ] || name=file
    [ -e "$out/files/$name" ] && name="$(date +%s%N)-$name"
    if curl -sSfL --max-filesize 30000000 -o "$out/files/$name" "$url"; then
      echo "받음: $name"
    else
      echo "못 받음: $url" | tee -a "$out/download_errors.txt"
    fi
  done || true
