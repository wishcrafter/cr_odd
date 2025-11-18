"""공통 유틸리티 함수 (wish25 프로젝트용)"""
import pandas as pd
import requests
import os
from datetime import datetime
import logging

# 로깅 설정
logger = logging.getLogger('orderqueen_crawler')
logger.setLevel(logging.INFO)

# 환경변수에서 설정 가져오기 (wish25 프로젝트의 기존 환경 변수와 호환)
OQ_ID = os.getenv('OQ_ID')
OQ_PASSWORD = os.getenv('OQ_PASSWORD')

# Supabase 환경 변수 (기존 wish25 프로젝트와 호환)
SUPABASE_URL = os.getenv('SUPABASE_URL') or os.getenv('NEXT_PUBLIC_SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY') or os.getenv('SUPABASE_SERVICE_KEY')

# 점포 코드 리스트
STORE_CODES = ['1001', '1003', '1004', '1005']


def process_excel_data(excel_data: bytes, store_code: str) -> int:
    """엑셀 데이터를 처리하고 Supabase에 업로드"""
    try:
        logger.info(f"엑셀 데이터 처리 시작, 점포 코드: {store_code}")
        
        # BytesIO를 사용하여 엑셀 데이터 읽기
        from io import BytesIO
        df = pd.read_excel(BytesIO(excel_data), header=2)
        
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
        logger.error(f"파일 처리 중 오류 발생: {str(e)}")
        raise

