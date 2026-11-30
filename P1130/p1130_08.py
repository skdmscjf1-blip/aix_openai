
import os
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

# 1. .env 파일에서 OpenAI API KEY 가져오기
load_dotenv()
api_key = os.getenv('open_ai_key')

# 2. OpenAI API 연결하기
client = OpenAI(api_key=api_key)

# 3. 오늘 날짜 가져오기
today = datetime.now()

# 4. 이번 달 시작 날짜와 현재 날짜 구하기
start_date = today.strftime('%Y-%m-01')
end_date = today.strftime('%Y-%m-%d')

print('=' * 60)
print('AI 유튜브 역사 스토리 TOP 10 검색 프로그램')
print('=' * 60)

print('검색 시작 날짜 :', start_date)
print('검색 종료 날짜 :', end_date)
print('유튜브 영상을 검색하고 있습니다.')
print()

# 5. AI에게 전달할 검색 내용 작성하기
message = f'''
검색 기간 : {start_date} ~ {end_date}

위 기간에 새롭게 업로드된 유튜브 영상 중
한국어 역사 스토리 관련 영상을 검색해주세요.

확인 가능한 영상 중 조회수가 가장 높은
영상 10개를 찾아주세요.
'''

# 6. OpenAI API에 검색 요청하기
try:
    response = client.responses.create(
        model='gpt-6.2-astra',

        # 실시간 인터넷 검색 기능 사용하기
        tools=[{"type": "web_search"}],

        # 인터넷 검색 기능을 반드시 사용하도록 설정
        tool_choice='required',

        # AI의 역할과 검색 조건 설정하기
        instructions='''
        당신은 전문 유튜브 콘텐츠 데이터 분석가입니다.

        [검색 조건]
        1. 실제 유튜브에 존재하는 영상만 검색하세요.
        2. 지정한 기간에 업로드된 영상만 선정하세요.
        3. 한국사, 세계사, 역사적 인물, 역사적 사건,
           역사 스토리 관련 영상을 검색하세요.
        4. 쇼츠와 일반 영상을 모두 포함하세요.
        5. 실제 확인 가능한 누적 조회수를 기준으로
           높은 순서대로 정렬하세요.
        6. 중복된 영상은 제외하세요.
        7. 제목, 조회수, 날짜, URL을 지어내지 마세요.
        8. 조회수를 확인할 수 없는 영상은 제외하세요.
        9. 검증된 영상이 10개 미만이면 확인된 영상만
           출력하고 부족한 이유를 설명하세요.

        [출력 형식]
        순위 :
        영상 제목 :
        채널명 :
        조회수 :
        업로드 날짜 :
        영상 유형 :
        영상 URL :
        데이터 출처 :
        인기 요인 추정 :

        [최종 분석]
        인기 있는 역사 콘텐츠의 공통점 3가지
        인기 있는 역사 소재 5가지
        새로운 유튜브 영상 제작 소재 5가지

        전체 유튜브 순위가 아닌 검색으로 확인한
        영상 내 순위임을 명시해주세요.
        ''',

        # 위에서 작성한 검색 내용을 AI에게 전달하기
        input=message,

        # AI가 생성할 수 있는 최대 토큰 수
        max_output_tokens=6000
    )

    # 7. AI가 검색하고 분석한 결과 출력하기
    print(response.output_text)

# 8. 실행 중 오류가 발생하면 오류 내용 출력하기
except Exception as e:
    print('오류 발생 :', e)

print('=' * 60)
print('검색 완료')
