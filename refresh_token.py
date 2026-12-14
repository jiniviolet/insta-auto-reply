#!/usr/bin/env python3
"""
인스타그램 장기 토큰(60일짜리)을 새로 연장합니다.
새 토큰은 화면에 출력하지 않고 new_token.txt 파일에만 저장합니다.
(GitHub Actions 가 이 파일로 Secret 을 자동 업데이트한 뒤 바로 지웁니다)
"""

import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

token = os.environ.get("IG_ACCESS_TOKEN", "").strip()
if not token:
    sys.exit("❌ IG_ACCESS_TOKEN 이 비어 있어요.")

url = "https://graph.instagram.com/refresh_access_token?" + urllib.parse.urlencode(
    {"grant_type": "ig_refresh_token", "access_token": token}
)

try:
    with urllib.request.urlopen(url, timeout=30) as resp:
        data = json.load(resp)
except urllib.error.HTTPError as e:
    body = e.read().decode("utf-8", errors="replace")
    sys.exit(
        f"❌ 토큰 갱신 실패 (HTTP {e.code}): {body}\n"
        "   토큰이 이미 만료됐다면 README 4단계대로 새 토큰을 만들어 Secret 을 바꿔주세요."
    )

new_token = data.get("access_token")
if not new_token:
    sys.exit(f"❌ 응답에 새 토큰이 없어요: {list(data.keys())}")

with open("new_token.txt", "w", encoding="utf-8") as f:
    f.write(new_token)

days = int(data.get("expires_in", 0)) // 86400
print(f"✅ 토큰 갱신 완료. 앞으로 약 {days}일 동안 유효해요.")
