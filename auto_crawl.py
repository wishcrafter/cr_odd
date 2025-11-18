import requests
import datetime
import logging
import os
import time
import glob

# 로깅 설정
if not os.path.exists('logs'):
    os.makedirs('logs')

logging.basicConfig(
    filename='logs/auto_crawl.log',
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

def crawl_daily_sales():
    # 어제 날짜 가져오기
    yesterday = datetime.datetime.now() - datetime.timedelta(days=1)
    date_str = yesterday.strftime('%Y-%m-%d')
    
    # API 요청 설정
    url = 'http://localhost:456/crawl'
    headers = {'Content-Type': 'application/json'}
    store_codes = ['1001', '1003', '1004', '1005']
    
    try:
        logging.info(f'크롤링 시작: {date_str}')
        
        # API 요청 데이터
        data = {
            'startDate': date_str,
            'endDate': date_str
        }
        
        logging.info(f'요청 URL: {url}')
        logging.info(f'요청 데이터: {data}')
        
        # API 호출 (최대 3번 재시도)
        max_retries = 3
        retry_delay = 5  # 5초 대기
        
        for attempt in range(max_retries):
            try:
                response = requests.post(url, json=data, headers=headers)
                response.raise_for_status()
                break
            except requests.exceptions.RequestException as e:
                if attempt == max_retries - 1:
                    raise
                logging.warning(f'API 호출 실패 (시도 {attempt + 1}/{max_retries}): {str(e)}')
                time.sleep(retry_delay)
        
        # 응답 확인
        result = response.json()
        logging.info(f'응답 상태 코드: {response.status_code}')
        logging.info(f'응답 결과: {result}')
        
        if result.get('status') == 'success' and result.get('processed_records', 0) > 0:
            # 파일 다운로드 대기
            time.sleep(20)  # 파일 다운로드 및 처리 대기 시간 증가
            
            for store_code in store_codes:
                pattern = f"{store_code}_일별현황__*.xlsx"
                files = glob.glob(os.path.join('downloads', pattern))
                if files:
                    latest_file = max(files, key=os.path.getctime)
                    logging.info(f'점포 {store_code}의 최신 파일: {latest_file}')
                else:
                    logging.warning(f'점포 {store_code}의 파일을 찾을 수 없습니다.')
            
            logging.info(f'크롤링 완료: {result.get("message")}')
            logging.info(f'처리된 파일 수: {result.get("store_count")}')
            logging.info(f'처리된 레코드 수: {result.get("processed_records")}')
        else:
            logging.warning('데이터가 없거나 처리되지 않았습니다.')
            
    except requests.exceptions.RequestException as e:
        logging.error(f'API 요청 오류: {str(e)}')
    except Exception as e:
        logging.error(f'처리 중 오류 발생: {str(e)}')

if __name__ == '__main__':
    crawl_daily_sales() 