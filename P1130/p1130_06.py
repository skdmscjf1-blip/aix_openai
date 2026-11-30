### 실시간 긴급의료조치를 단계별로 설명해줘

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI

load_dotenv()
api_key = os.getenv('open_ai_key')
# print(api_key)

message = input('긴급의료조치를 입력하세요.').strip()

client = OpenAI(api_key=api_key)
started_at = time.perf_counter()

first_delta_at = None
pieces = []
completed_response = None

try:
    response = client.responses.create(
        model = 'gpt-5.6',
        instructions = ('''당신은 베태랑 소방관 입니다 긴급의료조치에 대한 내용을 제안해주세요'''),
        input = message,
        # max_output_tokens = 500,
        stream = True
    )
    for event in response:
        if event.type == 'response.output_text.delta':
            if first_delta_at is None :
                first_delta_at = time.perf_counter()
            pieces.append(event.delta)
            print(event.delta,end='',flush=True)
        elif event.type =='response.completed':
            completed_response = event.response
except Exception as e:
    print(f'에러코드 : {e}')

finished_at = time.perf_counter()
print()
print('completed_response : ',completed_response)
if completed_response is None :
    raise RuntimeError('response.completed 이벤트를 받지 못함')

full_text = ''.join(pieces)

if not full_text.strip():
    raise RuntimeError('수집한 데이터가 없습니다.')

print()
# print(f'첫번째 출력된 시간 : {first_delta_at-started_at:.2f}초')
# print(f'전체 소요시간 : {finished_at-started_at:.2f}초')
print(f'수집한 전체 글자개수 : {len(full_text)} 개')
print('-'*80)
print(completed_response)
# print(f'완료 이벤트 확인  : {completed_response.status == 'completed'}')