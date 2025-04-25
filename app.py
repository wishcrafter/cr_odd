from flask import Flask, render_template, request, jsonify, send_file
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import pandas as pd
import os
import time
import requests
from datetime import datetime
from dotenv import load_dotenv
import numpy as np
import logging
from logging.handlers import RotatingFileHandler

# 로깅 설정
if not os.path.exists('logs'):
    os.makedirs('logs')
    
# 로거 설정
logger = logging.getLogger('orderqueen_app')
logger.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')

# 파일 핸들러
file_handler = RotatingFileHandler('logs/app.log', maxBytes=10485760, backupCount=10)
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# 콘솔 핸들러
console_handler = logging.StreamHandler()
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)

# .env 파일 로드
load_dotenv()

app = Flask(__name__)

# 환경변수에서 설정 가져오기
OQ_ID = os.getenv('OQ_ID')
OQ_PASSWORD = os.getenv('OQ_PASSWORD')
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

# 다운로드 경로 설정
DOWNLOAD_PATH = os.path.abspath(os.path.join(os.getcwd(), 'downloads'))
if not os.path.exists(DOWNLOAD_PATH):
    os.makedirs(DOWNLOAD_PATH)

# 점포 코드 리스트
STORE_CODES = ['1001', '1003', '1004', '1005']

def process_excel_file(file_path, store_code):
    """엑셀 파일을 처리하고 Supabase에 업로드"""
    try:
        logger.info(f"엑셀 파일 처리 시작: {file_path}, 점포 코드: {store_code}")
        
        # 엑셀 파일 읽기 (2행을 건너뛰고 3행을 헤더로 사용)
        df = pd.read_excel(file_path, header=2)
        
        # 열 번호를 기준으로 데이터 선택
        df_selected = pd.DataFrame({
            'sales_date': df.iloc[:, 0],  # 영업일자 (1번째 열)
            'total_amount': df.iloc[:, 2],  # 매출금액 (3번째 열)
            'card_amount': df.iloc[:, 11],  # 카드결제 (12번째 열)
            'cash_amount': df.iloc[:, 10],  # 현금결제 (11번째 열)
            'etc_amount': df.iloc[:, 13],  # 기타결제 (14번째 열)
            'transaction_count': df.iloc[:, 4]  # 판매건수 (5번째 열)
        })
        
        # store_id 추가
        df_selected['store_id'] = store_code
        
        # 날짜 형식 변환
        df_selected['sales_date'] = pd.to_datetime(df_selected['sales_date']).dt.date.astype(str)
        
        # null 값 제거 (sales_date가 없는 행은 제외)
        df_selected = df_selected.dropna(subset=['sales_date'])
        
        # 금액 컬럼들의 쉼표 제거 및 숫자 형식으로 변환
        amount_columns = ['total_amount', 'card_amount', 'cash_amount', 'etc_amount']
        for col in amount_columns:
            df_selected[col] = pd.to_numeric(df_selected[col].astype(str).str.replace(',', ''), errors='coerce')
            # NaN 값을 0으로 변환 (None이 아닌 0으로 변경)
            df_selected[col] = df_selected[col].fillna(0)
        
        # transaction_count를 정수형으로 변환
        df_selected['transaction_count'] = pd.to_numeric(df_selected['transaction_count'], errors='coerce').fillna(0).astype(int)
        
        # updated_at 추가
        df_selected['updated_at'] = datetime.now().isoformat()
        
        # store_id와 sales_date 조합의 중복 확인
        df_selected['unique_key'] = df_selected['store_id'] + '_' + df_selected['sales_date']
        df_selected = df_selected.drop_duplicates(subset=['unique_key'])
        df_selected = df_selected.drop(columns=['unique_key'])
        
        # DataFrame을 딕셔너리 리스트로 변환
        records = df_selected.to_dict('records')
        
        logger.info(f"처리할 레코드 수: {len(records)}")
        
        # 각 레코드별로 처리
        processed_count = 0
        for record in records:
            try:
                # 기존 데이터 확인
                check_url = f"{SUPABASE_URL}/rest/v1/sales?store_id=eq.{record['store_id']}&sales_date=eq.{record['sales_date']}"
                headers = {
                    'apikey': SUPABASE_KEY,
                    'Authorization': f'Bearer {SUPABASE_KEY}'
                }
                check_response = requests.get(check_url, headers=headers)
                existing_records = check_response.json()
                
                # 업데이트 또는 삽입
                headers['Content-Type'] = 'application/json'
                if existing_records:
                    # 기존 데이터가 있으면 업데이트
                    update_url = f"{SUPABASE_URL}/rest/v1/sales?store_id=eq.{record['store_id']}&sales_date=eq.{record['sales_date']}"
                    headers['Prefer'] = 'return=minimal'
                    response = requests.patch(update_url, headers=headers, json=record)
                else:
                    # 새로운 데이터 삽입
                    insert_url = f"{SUPABASE_URL}/rest/v1/sales"
                    headers['Prefer'] = 'return=minimal'
                    response = requests.post(insert_url, headers=headers, json=record)
                
                if response.status_code in [200, 201, 204]:
                    processed_count += 1
                else:
                    logger.error(f"레코드 처리 실패 (store_id: {record['store_id']}, date: {record['sales_date']}): {response.text}")
            
            except Exception as e:
                logger.error(f"레코드 처리 중 오류 발생: {str(e)}")
                continue
        
        logger.info(f"점포 {store_code} 데이터 업로드 완료: {processed_count}건 처리됨")
        return processed_count
        
    except Exception as e:
        logger.error(f"파일 처리 중 오류 발생 ({file_path}): {str(e)}")
        raise

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/status', methods=['GET'])
def status():
    """API 상태 확인 엔드포인트"""
    return jsonify({
        'status': 'ok',
        'timestamp': datetime.now().isoformat()
    })

@app.route('/crawl', methods=['POST'])
def crawl():
    try:
        data = request.get_json()
        start_date = data.get('startDate')
        end_date = data.get('endDate')
        
        logger.info(f"크롤링 시작: {start_date} ~ {end_date}")
        
        # 크롬 드라이버 설정
        chrome_options = Options()
        chrome_options.add_argument('--no-sandbox')
        chrome_options.add_argument('--disable-dev-shm-usage')
        chrome_options.add_argument('--disable-gpu')
        chrome_options.add_argument('--window-size=1920,1080')
        chrome_options.add_argument('--headless')  # 서버에서는 헤드리스 모드로 실행
        
        # 다운로드 경로 설정
        download_path = DOWNLOAD_PATH.replace('/', '\\')
        prefs = {
            "download.default_directory": download_path,
            "download.prompt_for_download": False,
            "download.directory_upgrade": True,
            "safebrowsing.enabled": True
        }
        chrome_options.add_experimental_option("prefs", prefs)
        
        # 크롬 드라이버 생성
        service = Service()
        driver = webdriver.Chrome(service=service, options=chrome_options)
        
        downloaded_files = []  # 다운로드된 파일 목록
        processed_records = 0  # 처리된 레코드 수
        
        try:
            # 로그인 처리
            driver.set_page_load_timeout(30)
            driver.get("https://www.orderqueen.kr/backoffice_admin/login.itp")
            time.sleep(3)
            
            wait = WebDriverWait(driver, 10)
            
            # ID 입력
            try:
                username = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#userId.txt_login")))
                username.clear()
                username.send_keys(OQ_ID)
                logger.info("ID 입력 완료")
            except Exception as e:
                logger.error(f"ID 입력 필드를 찾을 수 없습니다: {str(e)}")
                raise
            
            # 비밀번호 입력
            try:
                password = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "input#pw.txt_login")))
                password.clear()
                password.send_keys(OQ_PASSWORD)
                logger.info("비밀번호 입력 완료")
            except Exception as e:
                logger.error(f"비밀번호 입력 필드를 찾을 수 없습니다: {str(e)}")
                raise
            
            # 로그인 버튼 클릭
            try:
                login_button = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input#btnLoginNew.btn_login")))
                login_button.click()
                logger.info("로그인 버튼 클릭 완료")
            except Exception as e:
                logger.error(f"로그인 버튼을 찾을 수 없습니다: {str(e)}")
                raise
            
            time.sleep(3)
            
            # 각 점포별로 데이터 수집
            for store_code in STORE_CODES:
                try:
                    logger.info(f"점포 {store_code} 데이터 수집 시작")
                    
                    excel_url = f"https://www.orderqueen.kr/backoffice_admin/BSL01010_EXCEL.itp?currentPageNo=1&recordCountPerPage=15&pageSize=15&schStoreNm=&brandCd=yumice&schStoreNo={store_code}&schSDate={start_date}&schEDate={end_date}"
                    driver.get(excel_url)
                    
                    # 다운로드 대기 시간 증가 (서버 환경에서는 더 길게 설정)
                    time.sleep(10)
                    
                    list_of_files = os.listdir(DOWNLOAD_PATH)
                    if list_of_files:
                        latest_file = max([os.path.join(DOWNLOAD_PATH, f) for f in list_of_files], key=os.path.getctime)
                        
                        # 파일 이름에 점포코드 추가
                        file_dir = os.path.dirname(latest_file)
                        file_name = os.path.basename(latest_file)
                        new_file_name = f"{store_code}_{file_name}"
                        new_file_path = os.path.join(file_dir, new_file_name)
                        
                        if os.path.exists(new_file_path):
                            os.remove(new_file_path)
                        
                        os.rename(latest_file, new_file_path)
                        downloaded_files.append(new_file_path)
                        
                        # Supabase에 데이터 업로드
                        records_count = process_excel_file(new_file_path, store_code)
                        processed_records += records_count
                        
                        logger.info(f"점포 {store_code} 데이터 처리 완료")
                    else:
                        logger.warning(f"점포 {store_code}의 다운로드 파일을 찾을 수 없습니다.")
                    
                except Exception as e:
                    logger.error(f"점포 {store_code} 처리 중 오류 발생: {str(e)}")
            
            if not downloaded_files:
                logger.error("다운로드된 파일이 없습니다.")
                raise Exception("다운로드된 파일이 없습니다.")
            
            return jsonify({
                'status': 'success',
                'message': f'{start_date}부터 {end_date}까지의 데이터 수집이 완료되었습니다.',
                'files': downloaded_files,
                'store_count': len(downloaded_files),
                'processed_records': processed_records
            })
            
        finally:
            driver.quit()
        
    except Exception as e:
        logger.error(f"오류 발생: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

@app.route('/download/<path:filename>')
def download_file(filename):
    try:
        return send_file(filename, as_attachment=True)
    except Exception as e:
        logger.error(f"파일 다운로드 오류: {str(e)}")
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

if __name__ == '__main__':
    # 개발 환경에서는 디버그 모드로 실행
    app.run(debug=True)
else:
    # 프로덕션 환경에서는 호스트와 포트를 지정
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000))) 