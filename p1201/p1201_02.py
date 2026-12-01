# 멀티턴
# 여행지를 입력하면 경주에 부모님이랑 여행을 할꺼야,
# 부산에서 출발해서
# 경주 1박2일 여행코스를 추천
# 2박3일 여행코스로 변경해줘

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI

load_dotenv()
api_key = os.getenv('open_ai_key')
# print(api_key)

client = OpenAI(api_key=api_key)

ASSISTANT_INSTRUCTIONS = '''
당신은 여기어때 여행플랫폼에서 일하고있는 20년차 여행계획전문가 입니다.
[이동수단및 예상이동시간],[추천맛집],[추천숙박업체],[관광] 등으로 여행계획을 만들어주세요.

'''

def create_turn(user_input:str,previous_id:str|None):
    request_options : dict = {
        'model':'gpt-5.6-sol',
        'instructions':ASSISTANT_INSTRUCTIONS,
        'input': user_input,
        'max_output_tokens':5000, 
    }

    if previous_id is not None:
        request_options['previous_response_id'] = previous_id

    try:
        response = client.responses.create(**request_options,stream=True)

    except Exception as e:
        print(f'에러코드 : {e}')

    return response

ingredients = input('하고싶은 여행을 입력하세요.>>')

started_time = time.perf_counter()
first_delta_at = None

pieces:list[str] = []
completed_response = None
completed_response2 = None

first_response = create_turn(ingredients,previous_id=None)

print()

for event in first_response:
    if event.type == 'response.output_text.delta':
        if first_delta_at is None:
            first_delta_at = time.perf_counter()
        pieces.append(event.delta)
        print(event.delta,end='',flush=True)

    elif event.type == 'response.completed' :
        completed_response = event.response
        print(f'첫번째 response_id : {completed_response.id}')

print()
follow_up = input('추가 질문을 입력하세요.')
second_response = create_turn(follow_up,previous_id= completed_response.id)
print()

for event in second_response:
    if event in second_response:
        pieces.append(event.delta)
        print(event.delta,end='',flush=True)
    elif event.type == 'response.completed' :
        completed_response2 = event.response

finished_time = time.perf_counter()

all_txt = ''.join(pieces)
print()
print('전체글자수 : ',len(all_txt))
print('첫번쨰 id : ',completed_response.id)
print('두번째 id : ',completed_response2.id)
print('첫번째 응답까지 걸린 시간: ',first_delta_at-started_time)
print('실행시간 : ',finished_time-started_time)