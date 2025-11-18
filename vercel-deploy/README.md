# OrderQueen 크롤링 - Vercel 배포 버전

이 폴더는 Vercel에 배포하기 위한 버전입니다.

## ⚠️ Next.js 프로젝트에 통합하기

**이미 Next.js 프로젝트가 있다면** `NEXTJS_INTEGRATION.md` 파일을 참고하세요!
Vercel에서는 Next.js와 Python 서버리스 함수를 함께 사용할 수 있습니다.

## 주요 변경사항

1. **Selenium → Playwright**: Vercel 서버리스 환경에 더 적합한 Playwright 사용
2. **Flask → Vercel 서버리스 함수**: Flask 앱을 Vercel 서버리스 함수로 변환
3. **파일 시스템 → 메모리 처리**: 다운로드 파일을 디스크에 저장하지 않고 메모리에서 직접 처리

## 배포 전 준비사항

### 1. 환경 변수 설정

Vercel 대시보드에서 다음 환경 변수를 설정해야 합니다:

- `OQ_ID`: OrderQueen 로그인 ID
- `OQ_PASSWORD`: OrderQueen 로그인 비밀번호
- `SUPABASE_URL`: Supabase 프로젝트 URL
- `SUPABASE_KEY`: Supabase API 키

### 2. Playwright 브라우저 설치

Vercel 빌드 시 Playwright 브라우저를 설치해야 합니다. `package.json`을 추가하거나 빌드 명령어에 포함시켜야 합니다.

### 3. 배포 방법

```bash
# Vercel CLI 설치 (없는 경우)
npm i -g vercel

# 배포
cd vercel-deploy
vercel
```

또는 GitHub에 푸시하고 Vercel 대시보드에서 프로젝트를 연결하세요.

## 주의사항

- Vercel 서버리스 함수는 최대 실행 시간이 제한되어 있습니다 (기본 10초, Pro 플랜은 최대 300초)
- 크롤링 작업이 오래 걸릴 수 있으므로 `vercel.json`에서 `maxDuration`을 300초로 설정했습니다
- Pro 플랜이 필요할 수 있습니다

## 파일 구조

```
vercel-deploy/
├── api/
│   ├── crawl.py      # 크롤링 API 엔드포인트
│   └── status.py     # 상태 확인 API
├── utils.py          # 공통 유틸리티 함수
├── index.html        # 프론트엔드 페이지
├── requirements.txt  # Python 의존성
├── package.json      # Node.js 의존성 (Playwright 브라우저 설치용)
├── vercel.json       # Vercel 설정
├── .gitignore        # Git 무시 파일
└── README.md         # 이 파일
```

## 추가 참고사항

### Playwright 브라우저 설치

`package.json`에 `postinstall` 스크립트가 포함되어 있어 빌드 시 자동으로 Chromium 브라우저가 설치됩니다.

### Vercel 빌드 설정

Vercel은 자동으로 `package.json`을 감지하고 `postinstall` 스크립트를 실행합니다. 별도의 빌드 설정이 필요하지 않습니다.

### 실행 시간 제한

- Hobby 플랜: 최대 10초
- Pro 플랜: 최대 300초 (현재 설정값)

크롤링 작업이 10초 이상 걸릴 수 있으므로 Pro 플랜이 필요할 수 있습니다.

