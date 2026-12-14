#!/usr/bin/env python3
"""
인스타그램 댓글 자동 답글 봇 (무료 / GitHub Actions용)

- 최근 게시물에 새로 달린 댓글을 찾아서
- replies.txt 에 적어둔 문구 중 하나를 골라 답글로 달아줍니다.
- 이미 내가 답글을 단 댓글, 내가 직접 쓴 댓글은 건너뜁니다.

토큰 종류는 자동으로 구분합니다.
- EAA... 로 시작 (통합 로그인 / 시스템 사용자 토큰): graph.facebook.com 사용, IG_USER_ID 필요
- IG... 로 시작 (Instagram 로그인 토큰): graph.instagram.com 사용

외부 라이브러리 없이 파이썬 기본 기능만 사용합니다.
"""

import json
import os
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

def env_int(name, default):
    try:
        return int(os.environ.get(name, "") or default)
    except ValueError:
        return default


TOKEN = os.environ.get("IG_ACCESS_TOKEN", "").strip()
DRY_RUN = os.environ.get("DRY_RUN", "false").strip().lower() in ("1", "true", "yes")
MAX_COMMENT_AGE_HOURS = env_int("MAX_COMMENT_AGE_HOURS", 48)  # 이 시간보다 오래된 댓글은 무시
POSTS_TO_CHECK = env_int("POSTS_TO_CHECK", 10)                # 최근 게시물 몇 개를 확인할지
MAX_REPLIES_PER_RUN = env_int("MAX_REPLIES_PER_RUN", 20)      # 한 번 실행에 최대 답글 수
REPLIES_FILE = os.environ.get("REPLIES_FILE", "replies.txt")
HEART_REPLIES_FILE = os.environ.get("HEART_REPLIES_FILE", "heart_replies.txt")
KEYWORD_REPLIES_FILE = os.environ.get("KEYWORD_REPLIES_FILE", "keyword_replies.txt")
SKIP_KEYWORDS_FILE = os.environ.get("SKIP_KEYWORDS_FILE", "skip_keywords.txt")

# 하트 이모지 (색깔별 하트 포함)
HEARTS = set("❤♥❣💓💔💕💖💗💘💙💚💛💜💝💞💟🖤🤍🤎🧡🩷🩵🩶")
# ❤️, ❤️‍🔥 처럼 하트에 붙는 보조 문자
HEART_EXTRAS = set("\ufe0f\u200d🔥🩹")
IG_USER_ID = os.environ.get("IG_USER_ID", "").strip()

if TOKEN.startswith("IG"):
    # Instagram 로그인 토큰
    BASE_URL = "https://graph.instagram.com"
    ACCOUNT = "me"
    ACCOUNT_FIELDS = "user_id,username"
else:
    # 통합 로그인(Facebook) 토큰 - 인스타 계정 ID 로 호출
    BASE_URL = "https://graph.facebook.com"
    ACCOUNT = IG_USER_ID
    ACCOUNT_FIELDS = "id,username"


class ApiError(Exception):
    pass


def api(method, path, params=None, label=None):
    """인스타그램 API 호출. 오류 메시지에 토큰이 찍히지 않도록 label 만 표시합니다."""
    label = label or path
    if path.startswith("http"):
        # 페이지 넘김(next) 주소에는 토큰이 이미 들어 있음
        url, data = path, None
    else:
        query = dict(params or {})
        query["access_token"] = TOKEN
        encoded = urllib.parse.urlencode(query)
        url = f"{BASE_URL}/{path.lstrip('/')}"
        if method == "GET":
            url, data = f"{url}?{encoded}", None
        else:
            data = encoded.encode()

    req = urllib.request.Request(url, data=data, method=method)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            if e.code >= 500 and attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise ApiError(f"[{label}] HTTP {e.code}: {body}") from None
        except urllib.error.URLError as e:
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                continue
            raise ApiError(f"[{label}] 연결 실패: {e.reason}") from None


def get_all(path, params, label, max_pages=10):
    """페이지가 여러 개인 결과를 모두 가져옵니다."""
    items = []
    result = api("GET", path, params, label)
    for _ in range(max_pages):
        items.extend(result.get("data", []))
        next_url = result.get("paging", {}).get("next")
        if not next_url:
            break
        result = api("GET", next_url, label=f"{label} (다음 페이지)")
    return items


def parse_time(value):
    # 예: 2026-12-14T10:00:00+0000
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%S%z")


def load_replies(path, required=True):
    if not os.path.exists(path):
        if required:
            sys.exit(f"❌ 답글 문구 파일({path})이 없어요.")
        return []
    with open(path, encoding="utf-8") as f:
        lines = [line.strip() for line in f]
    replies = [line for line in lines if line and not line.startswith("#")]
    if not replies and required:
        sys.exit(f"❌ {path} 에 답글 문구가 하나도 없어요. 한 줄에 하나씩 적어주세요.")
    return replies


def load_keyword_rules(path):
    """
    keyword_replies.txt 형식:
        [예뻐, 이뻐]        <- 대괄호 안에 키워드 (쉼표로 구분)
        헤헿 고마워요☺️      <- 그 아래 줄들이 답글 문구
        칭찬 감동이에용🥹
    """
    rules = []
    if not os.path.exists(path):
        return rules
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("[") and line.endswith("]"):
                keywords = [k.strip().lower() for k in line[1:-1].split(",") if k.strip()]
                rules.append((keywords, []))
            elif rules:
                rules[-1][1].append(line)
    return [(k, r) for k, r in rules if k and r]


def match_keyword_rule(text, rules):
    t = (text or "").lower()
    for keywords, rule_replies in rules:
        if any(k in t for k in keywords):
            return rule_replies
    return None


def is_hearts_only(text):
    """댓글이 하트 이모지로만 이루어졌는지 확인 (띄어쓰기는 무시)"""
    chars = "".join((text or "").split())
    if not chars:
        return False
    return any(c in HEARTS for c in chars) and all(c in HEARTS or c in HEART_EXTRAS for c in chars)


def pick_reply(replies, last):
    choices = [r for r in replies if r != last] or replies
    return random.choice(choices)


def main():
    if not TOKEN:
        sys.exit("❌ IG_ACCESS_TOKEN 이 비어 있어요. GitHub Secrets 에 토큰을 넣었는지 확인해주세요.")

    if not ACCOUNT:
        sys.exit("❌ IG_USER_ID 가 비어 있어요. GitHub Secrets 에 인스타 계정 ID(1784…로 시작하는 숫자)를 넣어주세요.")

    replies = load_replies(REPLIES_FILE)
    heart_replies = load_replies(HEART_REPLIES_FILE, required=False)
    keyword_rules = load_keyword_rules(KEYWORD_REPLIES_FILE)
    skip_keywords = [k.lower() for k in load_replies(SKIP_KEYWORDS_FILE, required=False)]

    me = api("GET", ACCOUNT, {"fields": ACCOUNT_FIELDS}, "내 계정 정보")
    my_username = (me.get("username") or "").lower()
    print(f"👤 계정: @{me.get('username')}  |  모드: {'테스트(실제로 안 달아요)' if DRY_RUN else '실제 답글'}")

    media_result = api(
        "GET", f"{ACCOUNT}/media",
        {"fields": "id,timestamp,permalink", "limit": POSTS_TO_CHECK},
        "최근 게시물",
    )
    media_list = media_result.get("data", [])[:POSTS_TO_CHECK]
    print(f"📷 최근 게시물 {len(media_list)}개 확인 (댓글은 최근 {MAX_COMMENT_AGE_HOURS}시간 것만)")

    cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_COMMENT_AGE_HOURS)
    targets = []
    skipped = 0

    for media in media_list:
        comments = get_all(
            f"{media['id']}/comments",
            {"fields": "id,text,username,timestamp,replies{username}", "limit": 50},
            "댓글 목록",
        )
        for c in comments:
            username = (c.get("username") or "").lower()
            if not c.get("id") or username == my_username:
                continue  # 내가 쓴 댓글은 건너뜀
            if "timestamp" in c and parse_time(c["timestamp"]) < cutoff:
                continue  # 너무 오래된 댓글은 건너뜀
            reply_users = {
                (r.get("username") or "").lower()
                for r in (c.get("replies") or {}).get("data", [])
            }
            if my_username in reply_users:
                continue  # 이미 답글 단 댓글은 건너뜀
            text_lower = (c.get("text") or "").lower()
            if any(k in text_lower for k in skip_keywords):
                skipped += 1
                continue  # 질문(?) 등 직접 답할 댓글은 건너뜀
            targets.append(c)

    if skipped:
        print(f"🙋 직접 답할 댓글(건너뛰기 키워드 포함) {skipped}개는 답글을 달지 않았어요.")

    targets.sort(key=lambda c: c.get("timestamp", ""))
    if len(targets) > MAX_REPLIES_PER_RUN:
        print(f"⚠️ 답글 대상 {len(targets)}개 중 {MAX_REPLIES_PER_RUN}개만 이번에 달고, 나머지는 다음 실행 때 달아요.")
        targets = targets[:MAX_REPLIES_PER_RUN]

    if not targets:
        print("✅ 새로 답글 달 댓글이 없어요.")
        return

    done, failed, last = 0, 0, None
    for i, c in enumerate(targets):
        text = c.get("text")
        if heart_replies and is_hearts_only(text):
            pool = heart_replies  # 하트만 있는 댓글
        else:
            pool = match_keyword_rule(text, keyword_rules) or replies  # 키워드 댓글, 아니면 기본
        message = pick_reply(pool, last)
        preview = (c.get("text") or "").replace("\n", " ")[:40]
        if DRY_RUN:
            print(f"  🧪 @{c.get('username')}: \"{preview}\"  →  {message}")
            done += 1
        else:
            try:
                api("POST", f"{c['id']}/replies", {"message": message}, "답글 달기")
                print(f"  💬 @{c.get('username')}: \"{preview}\"  →  {message}")
                done += 1
            except ApiError as e:
                print(f"  ⚠️ @{c.get('username')} 답글 실패: {e}")
                failed += 1
            if i < len(targets) - 1:
                time.sleep(random.uniform(3, 8))  # 스팸처럼 보이지 않게 간격 두기
        last = message

    print(f"\n🎉 완료: {done}개 {'(테스트)' if DRY_RUN else '답글 달림'}" + (f", 실패 {failed}개" if failed else ""))
    if failed and not done:
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except ApiError as e:
        print(f"❌ 인스타그램 API 오류: {e}")
        print("   토큰이 만료됐거나 권한이 부족할 수 있어요. README 의 '문제 해결'을 확인해주세요.")
        sys.exit(1)
