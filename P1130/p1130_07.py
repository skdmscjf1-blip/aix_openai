
import os
from dotenv import load_dotenv
from openai import OpenAI

# 1. .env 파일에 저장된 API KEY 불러오기
load_dotenv()
api_key = os.getenv('open_ai_key')

# 2. OpenAI API 연결하기
client = OpenAI(api_key=api_key)

print('=' * 50)
print('AI 냉장고 요리 추천 프로그램')
print('=' * 50)

# 3. 사용자에게 냉장고 재료 입력받기
while True:
    food = input('냉장고 재료를 입력하세요(쉼표로 구분) : ')

    # 쉼표를 기준으로 재료를 나누고 빈칸 제거하기
    food_list = [x.strip() for x in food.split(',') if x.strip()]

    # 재료가 2개 이상이면 반복문 종료
    if len(set(food_list)) >= 2:
        break

    print('서로 다른 재료를 2개 이상 입력해주세요.')

print()
print('입력한 재료 :', food)
print('AI가 요리를 추천하고 있습니다.')
print('=' * 50)

# 4. OpenAI API에 요리 추천 요청하기
try:
    response = client.responses.create(
        model='gpt-5.6',

        # AI에게 역할과 답변 방법을 지정하기
        instructions='''
        당신은 20년 경력의 전문 요리사입니다.

        사용자가 입력한 냉장고 재료를 활용하여
        만들 수 있는 요리 3가지를 추천해주세요.

        다음 순서에 맞게 설명해주세요.

        1. 요리 이름
        2. 필요한 재료와 재료별 사용량
        3. 예상 조리 시간
        4. 요리 난이도
        5. 단계별 조리 방법
        6. 예상 칼로리

        사용자가 입력한 재료를 최대한 활용하고,
        추가로 필요한 재료는 따로 표시해주세요.
        초보자도 이해할 수 있게 쉽게 설명해주세요.
        ''',

        # 사용자가 입력한 재료를 AI에게 전달하기
        input=food,

        # AI가 생성할 수 있는 최대 토큰 수
        max_output_tokens=1000
    )

    # 5. AI가 생성한 요리 추천 결과 출력하기
    print(response.output_text)

# 6. API 연결이나 실행 중 오류가 발생하면 출력하기
except Exception as e:
    print('오류가 발생했습니다 :', e)

print('=' * 50)
print('요리 추천 프로그램 종료')
