# OrderQueen Selenium Crawler

OrderQueen 웹사이트에서 판매 데이터를 수집하여 Supabase 데이터베이스에 저장하는 Flask 애플리케이션입니다.

## 기능

- 여러 점포의 판매 데이터를 일괄 수집
- 엑셀 파일에서 필요한 데이터 추출
- Supabase 데이터베이스에 데이터 저장 (upsert)

## 설치 및 실행

```bash
# 저장소 클론
git clone https://github.com/wishcrafter/cr_order_selenium.git
cd cr_order_selenium

# 가상환경 생성 및 활성화
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows

# 필요한 패키지 설치
pip install -r requirements.txt

# 환경 변수 설정 (.env 파일 생성)
# OQ_ID=your_id
# OQ_PASSWORD=your_password
# SUPABASE_URL=your_supabase_url
# SUPABASE_KEY=your_supabase_key

# 애플리케이션 실행
python app.py
```

## 주의사항

- 이 애플리케이션은 Selenium을 사용하여 웹 크롤링을 수행합니다. 따라서 로컬 환경에서는 Chrome 브라우저가 설치되어 있어야 합니다.
- Vercel과 같은 서버리스 환경에 배포할 경우 Selenium 부분은 사용할 수 없습니다. 별도의 API 서버를 구성하여 크롤링 기능을 구현해야 합니다.

## Vercel 배포 안내

이 프로젝트는 Vercel에 배포할 수 있도록 수정되었습니다. 그러나 Selenium 기반 웹 크롤링은 Vercel 환경에서 작동하지 않습니다. Vercel 배포 버전은 Supabase 연결 테스트 및 API 엔드포인트만 제공합니다.

```bash
# Vercel CLI를 사용한 배포
npm install -g vercel
vercel
```

## 라이센스

MIT License 