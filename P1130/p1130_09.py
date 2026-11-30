
import os
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

# -------------------------------------------------
# 1. API KEY 가져오기 및 OpenAI 연결하기
# -------------------------------------------------

load_dotenv()
api_key = os.getenv('open_ai_key')

client = OpenAI(api_key=api_key)

model = 'gpt-6.2-astra'

# -------------------------------------------------
# 2. 이번 달 검색 기간 설정하기
# -------------------------------------------------

today = datetime.now()

start_date = today.strftime('%Y-%m-01')
end_date = today.strftime('%Y-%m-%d')

# AI의 역할 설정하기
instructions = '''
당신은 전문 역사 연구가이자
100만 구독자 유튜브 콘텐츠 기획자입니다.

역사적 사실을 기반으로 콘텐츠를 제작하세요.
확인되지 않은 정보는 사실처럼 작성하지 마세요.
기존 영상의 대본을 복제하지 말고
독창적인 콘텐츠를 제작해주세요.
'''

try:

    # -------------------------------------------------
    # 3. 첫 번째 요청 : 유튜브 영상 TOP 10 검색
    # -------------------------------------------------

    print('=' * 60)
    print('STEP 1. 유튜브 인기 영상 검색')
    print('=' * 60)

    response = client.responses.create(
        model=model,
        instructions=instructions,

        # 인터넷 검색 기능 사용하기
        tools=[{'type': 'web_search'}],
        tool_choice='required',

        input=f'''
        검색 기간 : {start_date} ~ {end_date}

        이번 달에 업로드된 한국어 유튜브 영상 중
        역사 스토리 관련 조회수 상위 10개를 검색해주세요.

        쇼츠와 일반 영상을 모두 포함해주세요.

        다음 항목을 출력해주세요.

        1. 순위
        2. 영상 제목
        3. 채널명
        4. 조회수
        5. 업로드 날짜
        6. 영상 URL
        7. 영상의 주요 역사 소재
        8. 데이터 출처

        실제 확인 가능한 정보만 출력하세요.
        조회수가 높은 순서대로 정렬하세요.
        10개 미만이면 부족한 순위를 지어내지 마세요.
        전체 유튜브가 아닌 검색 결과 내 순위임을 표시하세요.
        ''',

        # 이전 대화 정보를 저장하기 위한 설정
        store=True,
        max_output_tokens=6000
    )

    print(response.output_text)

    # 첫 번째 응답의 고유 ID 저장하기
    previous_id = response.id

    # -------------------------------------------------
    # 4. 두 번째 요청 : 10위 영상으로 스토리보드 제작
    # -------------------------------------------------

    print('=' * 60)
    print('STEP 2. 역사 스토리보드 제작')
    print('=' * 60)

    response = client.responses.create(
        model=model,
        instructions=instructions,

        # 첫 번째 요청의 대화 내용을 연결하기
        previous_response_id=previous_id,

        # 역사적 사실을 확인하기 위해 웹 검색 허용
        tools=[{'type': 'web_search'}],

        input='''
        앞에서 검색한 영상 중 10위 영상의
        역사적 소재를 활용해주세요.

        검증된 10위 영상이 없다면 스토리보드를
        만들지 말고 영상이 부족하다고 알려주세요.

        유튜브 쇼츠용 60초 스토리보드를 만들어주세요.

        [제작 조건]

        1. 영상 제목
        2. 영상 제작 목적
        3. 주요 시청 대상
        4. 썸네일 문구 3개
        5. 영상 시작 3초의 강력한 후킹
        6. 전체 영상 길이 60초
        7. 총 10개의 장면 구성

        [장면별 작성 항목]

        - 장면 번호
        - 시작 시간과 종료 시간
        - 화면 구성
        - 나레이션 대본
        - 화면 자막
        - 카메라 움직임
        - 배경음악 및 효과음
        - 이미지 생성용 영어 프롬프트
        - 동영상 생성용 영어 프롬프트

        마지막에는 역사적 사실의 출처와
        유튜브 설명란, 추천 해시태그를 작성해주세요.

        기존 영상의 대본을 복제하지 말고
        새로운 관점으로 스토리보드를 제작해주세요.
        ''',

        store=True,
        max_output_tokens=6000
    )

    print(response.output_text)

    # 두 번째 응답의 ID로 변경하기
    previous_id = response.id

    # -------------------------------------------------
    # 5. 멀티턴 대화 시작하기
    # -------------------------------------------------

    print('=' * 60)
    print('STEP 3. 스토리보드 수정 및 추가 제작')
    print('프로그램을 끝내려면 종료를 입력하세요.')
    print('=' * 60)

    while True:

        # 사용자에게 추가 요청 입력받기
        message = input('\n사용자 : ').strip()

        # 종료를 입력하면 반복문 끝내기
        if message == '종료':
            print('프로그램을 종료합니다.')
            break

        # 아무것도 입력하지 않으면 다시 입력받기
        if not message:
            continue

        # 이전 대화 내용을 기억하면서 추가 요청하기
        response = client.responses.create(
            model=model,
            instructions=instructions,

            # 가장 최근 대화 내용을 연결하기
            previous_response_id=previous_id,

            # 필요한 경우 인터넷 검색하기
            tools=[{'type': 'web_search'}],

            input=message,
            store=True,
            max_output_tokens=6000
        )

        # AI가 생성한 결과 출력하기
        print('\nAI :')
        print(response.output_text)

        # 방금 생성된 응답 ID로 업데이트하기
        previous_id = response.id

# -------------------------------------------------
# 6. 오류가 발생하면 오류 내용 출력하기
# -------------------------------------------------

except Exception as e:
    print('오류 발생 :', e)
