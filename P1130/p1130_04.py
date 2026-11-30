# 데이터분석 프로젝트 기획에 따른 단계별 추천을 해주는 프로그램을 구현하시오.
# 일기예보를 활용한 사업, 상권분석 프로젝트 , 주식예측분석,추천프로그램 , 건강관리
# [프로젝트 제목],[기획의도],[4p분석],[실행방안]

import os
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import time

load_dotenv()
api_key = os.getenv('open_ai_key')
# print(api_key)

message = input('하고싶은 프로젝트를 입력하세요.')

client = OpenAI(api_key=api_key)

started_at = time.perf_counter()

try : 
    response = client.responses.create(
        model = 'gpt-5.6',
        instructions='''당신은 대한민국 사람이면서 미국에 실리콘벨리에서 ai및 python언어,c언어으로 관련일하고 있는
        20년차 앱개발자입니다.
        [프로젝트 제목],[기획의도],[4p분석],[실행방안]로 구분해서 프로젝트를 제안해주세요.''',
        input = message,
        max_output_tokens=1000
    )


except Exception as e:
    print('에러코드 : ',e)


finished_at = time.perf_counter() # 현재시간저장 : 종료시간
result = response.output_text.strip()
# 답변출력

print(' [답변] ')
print(result)
print('-'*80)
print(f'전체소요시간 : {finished_at-started_at:.2f}초')