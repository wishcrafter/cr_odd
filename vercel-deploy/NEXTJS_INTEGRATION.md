# Next.js 프로젝트 통합 가이드

이 크롤링 기능을 기존 Next.js 프로젝트에 통합하는 방법입니다.

## 방법 1: Next.js API Routes에서 Python 함수 호출 (권장)

기존 Next.js 프로젝트의 API Routes에서 Python 서버리스 함수를 호출합니다.

### 1. Python 서버리스 함수 추가

기존 Next.js 프로젝트 루트에 다음 구조를 추가하세요:

```
your-nextjs-project/
├── api/                    # Python 서버리스 함수
│   ├── crawl.py
│   └── status.py
├── lib/                    # Python 유틸리티 (선택사항)
│   └── utils.py
├── pages/                  # Next.js Pages Router
│   └── api/
│       └── crawl.js        # Next.js API Route (프록시)
└── app/                    # Next.js App Router (선택사항)
    └── api/
        └── crawl/
            └── route.js    # Next.js API Route (프록시)
```

### 2. Next.js API Route 생성 (Pages Router)

`pages/api/crawl.js` 파일 생성:

```javascript
export default async function handler(req, res) {
  if (req.method !== 'POST') {
    return res.status(405).json({ error: 'Method not allowed' });
  }

  try {
    // Python 서버리스 함수를 직접 호출
    // Vercel에서는 /api/crawl.py로 자동 라우팅됩니다
    const response = await fetch(`${process.env.VERCEL_URL || 'http://localhost:3000'}/api/crawl.py`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(req.body),
    });

    const data = await response.json();
    res.status(response.status).json(data);
  } catch (error) {
    res.status(500).json({ error: error.message });
  }
}
```

### 3. Next.js API Route 생성 (App Router)

`app/api/crawl/route.js` 파일 생성:

```javascript
export async function POST(request) {
  try {
    const body = await request.json();
    
    // Python 서버리스 함수를 직접 호출
    const response = await fetch(`${process.env.VERCEL_URL || 'http://localhost:3000'}/api/crawl.py`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(body),
    });

    const data = await response.json();
    return Response.json(data, { status: response.status });
  } catch (error) {
    return Response.json({ error: error.message }, { status: 500 });
  }
}
```

## 방법 2: Python 서버리스 함수 직접 사용

Python 서버리스 함수를 직접 호출하고, Next.js 프론트엔드에서 사용합니다.

### 1. Python 파일 복사

`vercel-deploy/api/` 폴더의 파일들을 Next.js 프로젝트의 루트에 복사:

```bash
# Python 서버리스 함수
cp vercel-deploy/api/crawl.py your-nextjs-project/api/
cp vercel-deploy/api/status.py your-nextjs-project/api/
cp vercel-deploy/utils.py your-nextjs-project/lib/
```

### 2. vercel.json 수정

기존 Next.js 프로젝트의 `vercel.json`에 Python 빌드 설정 추가:

```json
{
  "version": 2,
  "builds": [
    {
      "src": "package.json",
      "use": "@vercel/next"
    },
    {
      "src": "api/**/*.py",
      "use": "@vercel/python"
    }
  ],
  "routes": [
    {
      "src": "/api/(.*\\.py)",
      "dest": "api/$1"
    }
  ],
  "functions": {
    "api/crawl.py": {
      "maxDuration": 300
    }
  }
}
```

### 3. requirements.txt 추가

Next.js 프로젝트 루트에 `requirements.txt` 추가:

```
pandas==2.1.1
openpyxl==3.1.2
requests==2.32.3
python-dotenv==1.1.0
numpy==1.26.0
playwright==1.40.0
```

### 4. package.json에 Playwright 추가

```json
{
  "scripts": {
    "postinstall": "playwright install chromium"
  },
  "dependencies": {
    "playwright": "^1.40.0"
  }
}
```

### 5. 프론트엔드에서 사용

```javascript
// React 컴포넌트 예시
async function handleCrawl(startDate, endDate) {
  const response = await fetch('/api/crawl.py', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      startDate,
      endDate,
    }),
  });

  const data = await response.json();
  return data;
}
```

## 방법 3: Next.js API Route에서 직접 크롤링 로직 실행 (비권장)

Python 대신 Node.js에서 크롤링을 수행하는 방법이지만, Playwright를 Node.js로 사용해야 하므로 복잡합니다.

## 권장 구조

```
your-nextjs-project/
├── api/                    # Python 서버리스 함수
│   ├── crawl.py
│   └── status.py
├── lib/                    # Python 유틸리티
│   └── utils.py
├── pages/                  # Next.js Pages
│   ├── index.js           # 크롤링 UI 페이지
│   └── api/
│       └── crawl.js       # (선택사항) 프록시 API
├── app/                    # Next.js App Router (선택사항)
│   ├── page.js            # 크롤링 UI 페이지
│   └── api/
│       └── crawl/
│           └── route.js   # (선택사항) 프록시 API
├── requirements.txt        # Python 의존성
├── package.json           # Node.js 의존성
└── vercel.json            # Vercel 설정
```

## 환경 변수 설정

Vercel 대시보드에서 다음 환경 변수를 설정하세요:

- `OQ_ID`
- `OQ_PASSWORD`
- `SUPABASE_URL`
- `SUPABASE_KEY`

## 주의사항

1. **실행 시간 제한**: Pro 플랜이 필요할 수 있습니다 (최대 300초)
2. **Playwright 브라우저**: `package.json`의 `postinstall` 스크립트가 자동으로 설치합니다
3. **API 경로**: Python 서버리스 함수는 `/api/crawl.py`로 접근 가능합니다

