"""Vercel 서버리스 함수: 크롤링 API (wish25 프로젝트용)"""
from http.server import BaseHTTPRequestHandler
import json
import os
import sys
import time
from playwright.sync_api import sync_playwright
import logging

# 프로젝트 루트를 경로에 추가
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib.python_utils import OQ_ID, OQ_PASSWORD, STORE_CODES, process_excel_data

# 로깅 설정
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger('crawl_api')


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            # 요청 본문 읽기
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length)
            data = json.loads(body.decode('utf-8'))
            
            start_date = data.get('startDate')
            end_date = data.get('endDate')
            
            if not start_date or not end_date:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({
                    'status': 'error',
                    'message': '시작일과 종료일을 모두 입력해주세요.'
                }).encode('utf-8'))
                return
            
            logger.info(f"크롤링 시작: {start_date} ~ {end_date}")
            
            downloaded_files = []  # 다운로드된 파일 데이터
            processed_records = 0  # 처리된 레코드 수
            
            # Playwright로 크롤링 실행
            with sync_playwright() as p:
                # 브라우저 실행
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    viewport={'width': 1920, 'height': 1080}
                )
                page = context.new_page()
                
                try:
                    # 로그인 페이지로 이동
                    page.goto("https://www.orderqueen.kr/backoffice_admin/login.itp", wait_until='networkidle')
                    time.sleep(2)
                    
                    # ID 입력
                    page.fill("input#userId.txt_login", OQ_ID)
                    logger.info("ID 입력 완료")
                    
                    # 비밀번호 입력
                    page.fill("input#pw.txt_login", OQ_PASSWORD)
                    logger.info("비밀번호 입력 완료")
                    
                    # 로그인 버튼 클릭
                    page.click("input#btnLoginNew.btn_login")
                    logger.info("로그인 버튼 클릭 완료")
                    
                    # 로그인 완료 대기
                    page.wait_for_load_state('networkidle')
                    time.sleep(3)
                    
                    # 각 점포별로 데이터 수집
                    for store_code in STORE_CODES:
                        try:
                            logger.info(f"점포 {store_code} 데이터 수집 시작")
                            
                            excel_url = f"https://www.orderqueen.kr/backoffice_admin/BSL01010_EXCEL.itp?currentPageNo=1&recordCountPerPage=15&pageSize=15&schStoreNm=&brandCd=yumice&schStoreNo={store_code}&schSDate={start_date}&schEDate={end_date}"
                            
                            # 다운로드 경로 설정
                            download_path = f"/tmp/{store_code}_download.xlsx"
                            
                            # 파일 다운로드 대기
                            with page.expect_download() as download_info:
                                page.goto(excel_url, wait_until='networkidle')
                                time.sleep(3)  # 다운로드 시작 대기
                            
                            download = download_info.value
                            
                            # 파일 저장 후 읽기
                            download.save_as(download_path)
                            with open(download_path, 'rb') as f:
                                excel_data = f.read()
                            
                            # 임시 파일 삭제
                            try:
                                os.remove(download_path)
                            except:
                                pass
                            
                            if excel_data:
                                # Supabase에 데이터 업로드
                                records_count = process_excel_data(excel_data, store_code)
                                processed_records += records_count
                                downloaded_files.append({
                                    'store_code': store_code,
                                    'size': len(excel_data)
                                })
                                logger.info(f"점포 {store_code} 데이터 처리 완료")
                            else:
                                logger.warning(f"점포 {store_code}의 다운로드 파일이 비어있습니다.")
                        
                        except Exception as e:
                            logger.error(f"점포 {store_code} 처리 중 오류 발생: {str(e)}")
                            continue
                
                finally:
                    browser.close()
            
            if not downloaded_files:
                self.send_response(500)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Access-Control-Allow-Origin', '*')
                self.end_headers()
                self.wfile.write(json.dumps({
                    'status': 'error',
                    'message': '다운로드된 파일이 없습니다.'
                }).encode('utf-8'))
                return
            
            # 성공 응답
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({
                'status': 'success',
                'message': f'{start_date}부터 {end_date}까지의 데이터 수집이 완료되었습니다.',
                'store_count': len(downloaded_files),
                'processed_records': processed_records
            }).encode('utf-8'))
        
        except Exception as e:
            logger.error(f"오류 발생: {str(e)}")
            self.send_response(500)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Access-Control-Allow-Origin', '*')
            self.end_headers()
            self.wfile.write(json.dumps({
                'status': 'error',
                'message': str(e)
            }).encode('utf-8'))

