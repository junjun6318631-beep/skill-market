# GitHub 이슈 양식 본문에서 "### <칸 이름>" 아래 첫 값을 꺼냅니다.
# 사용: python3 form-field.py <본문 파일> <칸 이름>
import sys
lines = open(sys.argv[1], encoding="utf8").read().replace("\r", "").split("\n")
for i, l in enumerate(lines):
    if l.startswith("###") and sys.argv[2] in l:
        for v in lines[i + 1:]:
            if v.startswith("###"):
                break
            v = v.strip().strip("`").strip().rstrip("/")
            if v and v != "_No response_":
                print(v)
                break
        break
