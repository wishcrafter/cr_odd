# wish25 프로젝트 통합 가이드

wish25 Next.js 프로젝트에 OrderQueen 크롤링 기능을 통합하는 방법입니다.

## 프로젝트 구조 확인

현재 wish25 프로젝트 구조:
```
wish25/
├── app/              # Next.js App Router
├── lib/              # 유틸리티 함수
├── hooks/            # React Hooks
├── types/            # TypeScript 타입
├── utils/            # 유틸리티
├── package.json
└── ...
```

## 통합 단계

### 1. Python 서버리스 함수 추가

프로젝트 루트에 `api/` 폴더를 생성하고 Python 파일들을 복사합니다:

```bash
# vercel-deploy 폴더에서 wish25 프로젝트로 복사
# wish25 프로젝트용 수정 버전 사용 (권장)
cp vercel-deploy/api/crawl_wish25.py ../wish25/api/crawl.py
cp vercel-deploy/api/status.py ../wish25/api/
cp vercel-deploy/lib/python_utils_wish25.py ../wish25/lib/python_utils.py
```

**또는 일반 버전 사용 시:**

```bash
cp vercel-deploy/api/crawl.py ../wish25/api/
cp vercel-deploy/api/status.py ../wish25/api/
cp vercel-deploy/utils.py ../wish25/lib/python_utils.py
```

그리고 `api/crawl.py`의 import를 수정:

```python
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib.python_utils import OQ_ID, OQ_PASSWORD, STORE_CODES, process_excel_data
```

**주의**: `utils.py`를 `lib/python_utils.py`로 이름을 변경하여 기존 `utils/` 폴더와 충돌을 방지합니다.

### 3. vercel.json 생성/수정

프로젝트 루트에 `vercel.json` 파일을 생성하거나 기존 파일을 수정합니다:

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

### 4. requirements.txt 추가

프로젝트 루트에 `requirements.txt` 파일을 추가합니다:

```
pandas==2.1.1
openpyxl==3.1.2
requests==2.32.3
python-dotenv==1.0.0
numpy==1.26.0
playwright==1.40.0
```

### 5. package.json 수정

기존 `package.json`에 Playwright 설치 스크립트를 추가합니다:

```json
{
  "scripts": {
    "postinstall": "playwright install chromium",
    // ... 기존 스크립트들
  },
  "dependencies": {
    "playwright": "^1.40.0",
    // ... 기존 의존성들
  }
}
```

### 6. Next.js API Route 생성 (선택사항)

Python 함수를 직접 호출하거나, Next.js API Route를 통해 프록시할 수 있습니다.

**방법 A: 직접 호출 (권장)**

프론트엔드에서 `/api/crawl.py`를 직접 호출합니다.

**방법 B: Next.js API Route 프록시**

`app/api/crawl/route.ts` 파일 생성:

```typescript
import { NextRequest, NextResponse } from 'next/server';

export async function POST(request: NextRequest) {
  try {
    const body = await request.json();
    const { startDate, endDate } = body;

    if (!startDate || !endDate) {
      return NextResponse.json(
        { error: '시작일과 종료일을 모두 입력해주세요.' },
        { status: 400 }
      );
    }

    // Python 서버리스 함수 직접 호출
    const baseUrl = process.env.VERCEL_URL 
      ? `https://${process.env.VERCEL_URL}` 
      : 'http://localhost:3000';
    
    const response = await fetch(`${baseUrl}/api/crawl.py`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ startDate, endDate }),
    });

    const data = await response.json();
    return NextResponse.json(data, { status: response.status });
  } catch (error: any) {
    console.error('Crawl API error:', error);
    return NextResponse.json(
      { 
        error: '크롤링 중 오류가 발생했습니다.',
        message: error.message 
      },
      { status: 500 }
    );
  }
}
```

### 7. React 컴포넌트 생성

크롤링 UI를 위한 컴포넌트를 생성합니다. 예를 들어 `app/crawl/page.tsx`:

```typescript
'use client';

import { useState } from 'react';

export default function CrawlPage() {
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    
    if (!startDate || !endDate) {
      setError('시작일과 종료일을 모두 선택해주세요.');
      return;
    }

    setLoading(true);
    setError(null);
    setResult(null);

    try {
      // 방법 A: Python 함수 직접 호출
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

      // 또는 방법 B: Next.js API Route 사용
      // const response = await fetch('/api/crawl', { ... });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.message || data.error || '크롤링 실패');
      }

      setResult(data);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto p-6">
      <h1 className="text-2xl font-bold mb-6">OrderQueen 데이터 수집</h1>
      
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block mb-2 font-semibold">시작일:</label>
          <input
            type="date"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
            required
            className="w-full p-2 border rounded"
          />
        </div>

        <div>
          <label className="block mb-2 font-semibold">종료일:</label>
          <input
            type="date"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
            required
            className="w-full p-2 border rounded"
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          className="w-full bg-blue-500 text-white py-2 px-4 rounded hover:bg-blue-600 disabled:bg-gray-400"
        >
          {loading ? '수집 중...' : '데이터 수집'}
        </button>
      </form>

      {error && (
        <div className="mt-4 p-4 bg-red-100 text-red-700 rounded">
          오류: {error}
        </div>
      )}

      {result && (
        <div className="mt-4 p-4 bg-green-100 text-green-700 rounded">
          <p>{result.message || '데이터 수집이 완료되었습니다.'}</p>
          {result.store_count && (
            <p>처리된 점포 수: {result.store_count}</p>
          )}
          {result.processed_records && (
            <p>처리된 레코드 수: {result.processed_records}</p>
          )}
        </div>
      )}
    </div>
  );
}
```

### 8. 환경 변수 설정

Vercel 대시보드에서 다음 환경 변수를 추가합니다:

- `OQ_ID` - OrderQueen 로그인 ID
- `OQ_PASSWORD` - OrderQueen 로그인 비밀번호
- `SUPABASE_URL` - (이미 설정되어 있을 수 있음)
- `SUPABASE_KEY` - Supabase 서비스 키 (서버용)

**참고**: 기존에 `SUPABASE_SERVICE_KEY`를 사용하고 있다면, `SUPABASE_KEY`도 같은 값으로 설정하거나, `lib/python_utils.py`에서 환경 변수 이름을 수정할 수 있습니다.

### 9. lib/python_utils.py 환경 변수 수정 (선택사항)

기존 Supabase 환경 변수와 일치시키려면:

```python
# lib/python_utils.py 수정
SUPABASE_URL = os.getenv('SUPABASE_URL') or os.getenv('NEXT_PUBLIC_SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY') or os.getenv('SUPABASE_SERVICE_KEY')
```

## 최종 프로젝트 구조

통합 후 예상 구조:

```
wish25/
├── api/                    # Python 서버리스 함수
│   ├── crawl.py
│   └── status.py
├── app/
│   ├── api/
│   │   └── crawl/
│   │       └── route.ts    # (선택사항) Next.js API Route
│   └── crawl/
│       └── page.tsx         # 크롤링 UI 페이지
├── lib/
│   └── python_utils.py      # Python 유틸리티
├── hooks/
├── types/
├── utils/
├── requirements.txt         # Python 의존성
├── package.json
├── vercel.json
└── ...
```

## 주의사항

1. **실행 시간 제한**: Vercel Pro 플랜이 필요할 수 있습니다 (최대 300초)
2. **Playwright 브라우저**: `postinstall` 스크립트가 자동으로 설치합니다
3. **환경 변수**: 기존 Supabase 환경 변수와 통합 확인
4. **파일 이름 충돌**: `utils.py`를 `python_utils.py`로 변경하여 기존 `utils/` 폴더와 충돌 방지

## 테스트

로컬에서 테스트하려면:

```bash
# Python 의존성 설치 (로컬 개발용)
pip install -r requirements.txt

# Playwright 브라우저 설치
npx playwright install chromium

# Next.js 개발 서버
npm run dev
```

Vercel에 배포하면 자동으로 Python 함수도 함께 배포됩니다.

