# 인스타 댓글 자동 답글 봇 (완전 무료)

내 인스타 게시물에 누가 댓글을 달면 15분 안에 **"감사합니당❤️"** 같은 답글을 자동으로 달아줘요.
GitHub Actions(무료)에서 돌아가서 컴퓨터를 꺼놔도 작동해요.

## 이렇게 작동해요

- 15분마다 최근 게시물 10개의 새 댓글을 확인해요.
- `replies.txt`에 적힌 문구 중 하나를 랜덤으로 골라 답글을 달아요.
- 다음 댓글은 **건너뛰어요**.
  - 내가 직접 쓴 댓글
  - 이미 내가 답글을 단 댓글
  - 48시간보다 오래된 댓글 (그래서 처음 켰을 때 옛날 댓글에 우르르 달리지 않아요)
- 토큰은 60일짜리인데, 매월 1일·15일에 자동으로 연장돼요.

## 준비물

- 인스타그램 **프로페셔널 계정** (크리에이터 또는 비즈니스)
- **Facebook 계정**: Meta 개발자 등록에 필요해요.
- **GitHub 계정**

전체 세팅은 30분 정도 걸려요. Meta 화면은 자주 바뀌어서 메뉴 이름이 조금 다를 수 있어요. 막히면 캡처해서 Claude에게 물어보세요.

---

## 1단계: GitHub 저장소 만들기

1. github.com → 오른쪽 위 **+** → **New repository**를 눌러요.
2. 이름은 자유롭게 정해요. 예: `insta-auto-reply`
3. **Public(공개)**을 선택해요.
   - 공개 저장소는 GitHub Actions를 **무제한 무료**로 쓸 수 있어요.
   - 토큰은 Secrets에 숨겨 보관하니까 공개해도 안전해요. 코드와 답글 문구만 보여요.
   - 비공개로 하고 싶다면 아래 "자주 묻는 질문"을 보세요.
4. **Create repository**를 눌러요.
5. **uploading an existing file**을 눌러 이 폴더 안의 파일을 **전부** 끌어다 놓아요.
   - `.github` 폴더도 꼭 포함해야 해요. 폴더째로 드래그하면 돼요.
   - 업로드 후 저장소에 `.github/workflows/auto-reply.yml` 파일이 보이면 성공이에요.
6. **Commit changes**를 눌러요.

## 2단계: Meta 개발자 앱 만들기

1. developers.facebook.com에 Facebook 계정으로 로그인해요. 처음이면 개발자 등록부터 해요.
2. **내 앱 → 앱 만들기**를 눌러요.
3. 앱 이름을 입력해요. 예: `ruba-auto-reply`
4. 사용 사례에서 **"Instagram에서 메시지 및 콘텐츠 관리"**(Manage messaging & content on Instagram)를 골라요.
5. 비즈니스 포트폴리오는 **"아직 연결 안 함"**으로 두고 앱을 만들어요.

> 앱은 **개발 모드** 그대로 두면 돼요. 내 계정에만 쓰는 거라 Meta 심사(앱 검수)가 필요 없어요.

## 3단계: 내 인스타 계정을 테스터로 추가

1. 앱 대시보드 왼쪽 메뉴 **앱 역할 → 역할**로 가요.
2. **사람 추가 → Instagram 테스터**를 고르고 내 인스타 아이디를 입력해요.
3. 인스타그램에서 초대를 수락해요.
   - 인스타 웹(instagram.com) 또는 앱: **설정 → 앱 및 웹사이트 → 테스터 초대** → 수락

## 4단계: 액세스 토큰 만들기

1. 앱 대시보드 → **사용 사례 → Instagram API → 맞춤 설정**으로 가요.
2. **권한** 목록에 아래 두 개가 있는지 확인해요. 없으면 추가해요.
   - `instagram_business_basic`
   - `instagram_business_manage_comments`
3. **"Instagram 로그인을 사용한 API 설정"** 화면으로 가요.
4. **액세스 토큰 생성**에서 **계정 추가**를 누르고 내 인스타로 로그인해 권한을 허용해요.
5. 계정 옆의 **토큰 생성**을 누르고, 나온 긴 토큰을 **복사**해요.
   - 이 토큰은 비밀번호 같은 거라서 아무 데도 공유하면 안 돼요.

## 5단계: GitHub에 토큰 저장 (Secret)

1. 내 저장소 → **Settings → Secrets and variables → Actions**로 가요.
2. **New repository secret**을 눌러요.
   - Name: `IG_ACCESS_TOKEN`
   - Secret: 4단계에서 복사한 토큰
3. **Add secret**을 눌러요.

## 6단계: 토큰 자동 연장용 키 만들기 (GH_PAT)

토큰이 60일마다 만료되니까, GitHub가 알아서 새 토큰으로 바꿔 넣을 수 있게 권한을 줘야 해요.

1. github.com/settings/personal-access-tokens 에 들어가서 **Generate new token**(Fine-grained)을 눌러요.
2. 아래처럼 설정해요.
   - Token name: `insta-token-refresh`
   - Expiration: 최대한 길게 (1년이면, 1년 뒤에 이 단계를 다시 하면 돼요)
   - Repository access: **Only select repositories** → 1단계에서 만든 저장소
   - Permissions → Repository permissions → **Secrets: Read and write**
3. **Generate token**을 누르고 토큰을 복사해요.
4. 5단계와 같은 곳에 Secret을 하나 더 추가해요.
   - Name: `GH_PAT`
   - Secret: 방금 복사한 토큰

## 7단계: 테스트하고 켜기

1. 저장소 → **Actions** 탭으로 가요. 안내가 나오면 "I understand… enable"을 눌러 켜요.
2. 왼쪽에서 **인스타 댓글 자동 답글** → **Run workflow**를 눌러요.
3. **테스트 모드가 체크된 상태**로 실행해요.
   - 실제로 답글을 달지 않고, 달 예정인 목록만 로그에 보여줘요.
   - 다른 계정으로 내 게시물에 댓글을 하나 달아두고 테스트하면 확인하기 좋아요.
4. 실행 기록을 눌러 로그에 `🧪 @아이디: "댓글" → 감사합니당❤️`처럼 나오면 성공이에요.
5. 이제 따로 할 건 없어요. 15분마다 **자동으로 실제 답글**이 달려요.
6. (권장) **인스타 토큰 자동 갱신** → **Run workflow**를 한 번 눌러서 자동 연장이 잘 되는지 확인해요.
   - 토큰을 만든 지 24시간이 지나야 연장돼요. 그래서 다음 날 눌러보세요.

---

## 답글 문구 바꾸기

저장소에서 `replies.txt`를 열고 ✏️ 연필 아이콘을 눌러 수정한 뒤 **Commit changes**를 누르면 돼요.

- 한 줄에 하나씩 적어요.
- 5개 이상 적어두면 같은 문구가 반복되지 않아 자연스러워요.

## 설정 바꾸기

`.github/workflows/auto-reply.yml`에서 아래 숫자를 바꿀 수 있어요.

| 항목 | 기본값 | 의미 |
|---|---|---|
| `cron: "*/15 * * * *"` | 15분 | 몇 분마다 확인할지 (`*/30`이면 30분) |
| `MAX_COMMENT_AGE_HOURS` | 48 | 이 시간보다 오래된 댓글은 무시 |
| `POSTS_TO_CHECK` | 10 | 최근 게시물 몇 개를 확인할지 |
| `MAX_REPLIES_PER_RUN` | 20 | 한 번에 최대 몇 개까지 답글을 달지 |

## 자주 묻는 질문

**Q. 진짜 무료예요?**
네. 공개 저장소는 GitHub Actions 사용이 무료예요. 인스타 공식 API도 무료예요.

**Q. 비공개 저장소로 하고 싶어요.**
비공개 저장소는 무료 실행 시간이 한 달에 정해져 있어요. `auto-reply.yml`의 cron을 `"*/30 * * * *"`(30분마다)로 바꾸면 대체로 무료 범위 안이에요.

**Q. 답글이 정확히 15분마다 달리지 않아요.**
GitHub의 예약 실행은 서버가 바쁘면 몇 분에서 수십 분까지 늦어질 수 있어요. 정상이에요.

**Q. 대댓글(댓글에 단 댓글)에는 답글이 안 달려요.**
인스타 API는 최상위 댓글에만 답글을 달 수 있어요.

**Q. 계정이 위험해지진 않나요?**
인스타 공식 API를 쓰고, 답글 사이에 3~8초씩 간격을 둬요. 그래도 문구가 하나뿐이면 스팸처럼 보일 수 있으니 여러 개 적어두세요.

## 문제 해결

GitHub는 실행이 실패하면 이메일로 알려줘요. 그때 Actions 탭에서 빨간 ❌ 실행을 눌러 로그를 확인하세요.

| 로그 메시지 | 해결 |
|---|---|
| `IG_ACCESS_TOKEN 이 비어 있어요` | 5단계 Secret 이름이 정확히 `IG_ACCESS_TOKEN`인지 확인해요 |
| `HTTP 400` / `Invalid OAuth access token` / `expired` | 토큰이 만료됐어요. 4단계로 새 토큰을 만들어 5단계 Secret을 바꿔요 |
| `HTTP 403` / `permission` | 4단계에서 `instagram_business_manage_comments` 권한이 있는지 확인해요 |
| `GH_PAT Secret 이 없어서…` | 6단계를 진행해요 |
| `gh: HTTP 403` (토큰 갱신 중) | GH_PAT 권한이 **Secrets: Read and write**인지, 저장소가 맞는지 확인해요 |
| 예약 실행이 멈춤 | Actions 탭에서 워크플로가 꺼져 있으면 **Enable workflow**를 눌러요 |

## 파일 구성

```
├── insta_auto_reply.py            # 댓글 확인 + 답글 달기
├── refresh_token.py               # 토큰 60일 연장
├── replies.txt                    # 답글 문구 (여기만 수정하면 돼요)
└── .github/workflows/
    ├── auto-reply.yml             # 15분마다 자동 실행
    └── refresh-token.yml          # 매월 1일·15일 토큰 연장
```
