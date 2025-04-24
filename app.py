from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import os
import requests
from datetime import datetime
from dotenv import load_dotenv
import numpy as np
import json

# .env 파일 로드
load_dotenv()

app = Flask(__name__)

# 환경변수에서 설정 가져오기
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
        
        # 금액 컬럼들의 쉼표 제거 및 숫자 형식으로 변환
        amount_columns = ['total_amount', 'card_amount', 'cash_amount', 'etc_amount']
        for col in amount_columns:
            df_selected[col] = pd.to_numeric(df_selected[col].astype(str).str.replace(',', ''), errors='coerce')
            # NaN 값을 None으로 변환
            df_selected[col] = df_selected[col].where(~df_selected[col].isna(), None)
            
            # Null 값에 기본값 0 설정 (not null 제약조건 해결)
            df_selected[col] = df_selected[col].fillna(0)
        
        # transaction_count를 정수형으로 변환
        df_selected['transaction_count'] = pd.to_numeric(df_selected['transaction_count'], errors='coerce').astype('Int64')
        # Int64 타입의 NaN값을 0으로 변환 (not null 제약조건 해결)
        df_selected['transaction_count'] = df_selected['transaction_count'].fillna(0)
        
        # updated_at 추가
        df_selected['updated_at'] = datetime.now().isoformat()
        
        # store_id와 sales_date 조합의 중복 확인
        df_selected['unique_key'] = df_selected['store_id'] + '_' + df_selected['sales_date']
        df_selected = df_selected.drop_duplicates(subset=['unique_key'])
        df_selected = df_selected.drop(columns=['unique_key'])
        
        # DataFrame을 딕셔너리 리스트로 변환
        records = df_selected.to_dict('records')
        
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
                    print(f"레코드 처리 실패 (store_id: {record['store_id']}, date: {record['sales_date']}): {response.text}")
            
            except Exception as e:
                print(f"레코드 처리 중 오류 발생: {str(e)}")
                continue
        
        print(f"점포 {store_code} 데이터 업로드 완료: {processed_count}건 처리됨")
        return processed_count
        
    except Exception as e:
        print(f"파일 처리 중 오류 발생 ({file_path}): {str(e)}")
        raise

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/health', methods=['GET'])
def health_check():
    return jsonify({
        'status': 'ok',
        'message': 'API is running'
    })

@app.route('/api/test-supabase', methods=['GET'])
def test_supabase():
    """Supabase 연결 테스트"""
    try:
        headers = {
            'apikey': SUPABASE_KEY,
            'Authorization': f'Bearer {SUPABASE_KEY}'
        }
        response = requests.get(f"{SUPABASE_URL}/rest/v1/sales?limit=1", headers=headers)
        
        if response.status_code == 200:
            return jsonify({
                'status': 'success',
                'message': 'Supabase 연결 성공',
                'data': response.json()
            })
        else:
            return jsonify({
                'status': 'error',
                'message': f'Supabase 연결 실패: {response.status_code}',
                'details': response.text
            }), 500
    
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'오류 발생: {str(e)}'
        }), 500

@app.route('/download/<path:filename>')
def download_file(filename):
    try:
        return send_file(filename, as_attachment=True)
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

# Vercel 배포를 위한 추가 설정
@app.route('/<path:path>')
def catch_all(path):
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True) 