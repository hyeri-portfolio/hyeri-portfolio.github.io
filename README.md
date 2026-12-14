# Hyeri Kim — Portfolio

빠르고 가벼운 정적 포트폴리오 사이트예요. 프레임워크 없이 HTML·CSS·JS만 쓰고, 빌드는 Python 기본 기능만으로 돌아가서 따로 설치할 게 없어요.

- 라이브 주소: https://hyeri-portfolio.github.io/
- `main` 브랜치에 푸시하면 GitHub Actions가 자동으로 빌드하고 배포합니다.

## 내용 수정하기

텍스트, 프로젝트, 링크는 모두 **`content.json`** 한 파일에 있어요.

| 항목 | 위치 |
| --- | --- |
| 상단 바 (직함 / 연도 / KO·EN 전환 / Profile 링크 / Contact 버튼) | `header` (`profile` = 프로필 링크 글자, `right` = 버튼 글자) |
| 로고 아래 두 줄 소개 | `hero.subtitle` |
| 소개 문단, 4개 항목 (Concepting, Quality Control …) | `about` |
| 프로필 페이지 (`/profile/`) | `profile` (아래 참고) |
| 프로젝트 | `projects` (아래 참고) |
| 홈 화면 카드 배치 | `home` (`pair` = 두 칸, `single` = 한 칸, `about` = 소개 박스) |
| 하단 문구, 이메일, 전화, SNS 링크 | `contact` (`links`에 `{"label": "Instagram", "url": "https://…"}`를 넣으면 나타나요) |

### 프로필 페이지의 구성

```
role        이름 아래 한 줄 ("Art Director + AI Director" → 괄호로 나눠서 표시)
summary     요약 문단,  facts  오른쪽 정보 표 [["Based in", "Seoul, South Korea"], …]
stats       숫자 카드 [{"value": "11,000+", "label": "…", "note": "작은 위 글씨"}]
experience  회사, 직함, 기간, 설명 + items (kind, title, period, points, links: [{"slug": "jongga"}])
            links의 slug는 프로젝트 주소이고, 버튼 글자는 그 프로젝트 제목이 자동으로 들어가요
skills, software   태그 목록,  awards  [{"title", "org", "date"}]
education   [{"title", "detail", "date"}],  languages  [["Korean", "Native"], …]
```

### 프로젝트 한 개의 구성

```
slug       주소 (projects/<slug>/)
title, tag, year
cover      홈 카드 이미지. "focus": "40% 50%"로 잘리는 위치 조정
hero       프로젝트 페이지 맨 위 이미지 (없으면 cover)
           "ratio": "natural" → 원본 비율 그대로, "fit": "contain" → 세로 포스터를 잘리지 않게 가운데
overview   개요 문단
meta       오른쪽 정보 표 [["Client", "…"], ["Role", "줄1
줄2"]]
chapters   작업 단위 섹션. 왼쪽 글 + 오른쪽 이미지 묶음
  eyebrow, title
  blocks     [{"label": "Background", "text": "…"}, {"label": "Creative", "lead": "굵은 첫 줄", "text": "…"}]
  highlight  크게 강조할 한 줄,  notes  작은 주석,  role  담당 역할
  links      [{"label": "On Air", "url": "…"}]
  cols       이미지 칸 수,  ratio  모든 이미지를 같은 비율로 맞출 때
  media      [{"src", "w", "h", "alt", "span": 2, "caption": "…"}]
```

### 이미지·영상 바꾸기

1. 파일을 `assets/img/work/<slug>/` 아래에 넣어요 (예: `assets/img/work/jongga/01.webp`).
2. `content.json`의 해당 `src`를 그 경로로 바꾸고, `w`·`h`에 원본 픽셀 크기를 적어요 (로딩 중 레이아웃이 흔들리지 않게 해요).
3. 큰 이미지 옆에 같은 이름의 `-960.webp`(가로 960px) 파일이 있으면 모바일·작은 칸에서 자동으로 그걸 불러와요.
4. 영상(`.mp4`, `.webm`)도 바로 쓸 수 있어요. 화면에 보일 때만 불러와서 재생해요. `poster`에 대표 이미지를 지정해 주세요.

팁: 이미지는 가로 2000px 안팎의 **WebP**로 저장하면 화질 대비 용량이 가장 작아요.

### 한국어 페이지 (KO / EN)

사이트는 영어(`/`)와 한국어(`/ko/`) 두 벌로 만들어져요. 상단 바의 **KO / EN**을 누르면 지금 보던 페이지의 다른 언어 버전으로 이동해요.

- **바뀌는 범위**: 콘텐츠(프로젝트 제목·설명·캡션·정보 값, 소개 글, 프로필 내용)만 한국어가 돼요. 상단 바, 로고 아래 부제, 하단 연락처 문구, 이름, 그리고 Overview·Client·Role·Background·On Air 같은 항목 이름은 두 언어 모두 영어 그대로예요.
- **글**: `content.ko.json`에 영어 문장 → 한국어 문장이 짝지어져 있어요. `content.json`의 영어 문장을 고치면 `content.ko.json`의 같은 영어 문장(왼쪽)도 똑같이 고치고 한국어(오른쪽)를 적어 주세요. 짝이 없는 문장은 한국어 페이지에서 영어로 나오고, `python build.py`가 어떤 문장인지 알려줘요.
- **이미지**: 글씨가 들어간 이미지는 같은 폴더의 `ko/` 안에 한국어 원본을 같은 이름으로 넣어 두면 한국어 페이지에서 자동으로 그걸 써요 (예: `assets/img/work/jongga/ko/33.webp`). `ko/`에 없는 이미지는 영어 페이지와 같은 이미지를 써요.
- 한국어 글꼴은 Pretendard를 써요 (한국어 페이지에서만 불러와요).

### 대표 색상 바꾸기

화면 오른쪽 아래 색상 컨트롤러로 로고·부제·연락처 영역 등 빨간색 요소를 실시간으로 바꿔볼 수 있어요.
고른 색은 그 브라우저에만 저장되고, 방문자에게는 기본색이 보여요.

- 마음에 드는 색을 정했다면 **Copy**로 코드를 복사해 `content.json`의 `site.accent`에 넣으면 모두에게 적용돼요.
- 컨트롤러를 숨기려면 `content.json`의 `"colorControl": true`를 `false`로 바꾸세요.

## 로컬에서 미리보기

```powershell
python build.py --serve
```

브라우저에서 http://localhost:4321 을 열면 됩니다.

## 파일 구조

```
content.json            ← 사이트 내용 (여기만 고치면 됨)
content.ko.json         ← 한국어 페이지용 번역 (영어 문장 → 한국어)
build.py                ← content.json → dist/ 정적 페이지 생성 (영어는 dist/, 한국어는 dist/ko/)
assets/css/style.css    ← 스타일 (빌드 때 HTML 안에 인라인)
assets/js/main.js       ← 인트로, 스크롤 등장, 영상 지연 로딩
assets/img/work/        ← 프로젝트 이미지 (프로젝트별 폴더, 글씨 있는 이미지의 한국어판은 각 폴더의 ko/)
tools/make_logo.py      ← HYERI KIM 로고 글자 생성기
tools/make_og.py        ← 링크 공유 썸네일(assets/og.png) 생성기. 이름·부제를 바꾸면 `python tools/make_og.py` 다시 실행
.github/workflows/      ← 자동 배포
```
