# 여행 검색
# 여행지를 입력하면
# 여행제목 , 여행기간 , 교통편 , 일정, 이동시간, 식사장소,여행장소
# Pydantic Json형태로 리턴받아 출력하시오.
# 모더레이션도 포함해서 구현하시오.

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
from pydantic import BaseModel,Field

# 1. 맛집 정보
class Restaurant(BaseModel):
    name: str = Field(description='식당 이름 및 현지 명칭')
    menu: str = Field(description='대표 추천 메뉴')
    price: str = Field(description='1인당 예상 식사 비용 및 현지 화폐')
    reason: str = Field(description='맛집 추천 이유')


# 2. 관광지별 세부 일정
class TourActivity(BaseModel):
    start_time: str = Field(description='관광지 방문 시작 시간')
    end_time: str = Field(description='관광지 방문 종료 시간')
    place: str = Field(description='관광지 이름 및 현지 명칭')
    description: str = Field(description='관광지 특징 및 추천 이유')

    departure: str = Field(description='이전 출발 장소')
    transport: str = Field(description='출발 장소에서 관광지까지 이동 교통편')
    travel_time: str = Field(description='관광지까지 예상 이동시간')

    restaurants: list[Restaurant] = Field(
        max_length=2,
        description='식사 시간에 해당하면 주변 맛집 1~2개, 아니면 빈 리스트'
    )


# 3. 날짜별 여행 일정
class DailyPlan(BaseModel):
    day: int = Field(description='여행 일차')
    title: str = Field(description='해당 날짜의 여행 테마')
    area: str = Field(description='해당 날짜의 주요 여행 지역')

    activities: list[TourActivity] = Field(
        min_length=1,
        max_length=5,
        description='도착 및 출국 시간을 고려한 시간순 여행 일정'
    )


# 4. 전체 여행 계획
class TourPlan(BaseModel):
    title: str = Field(description='전체 여행 제목')
    destination: str = Field(description='여행 국가 및 도시')
    duration: str = Field(description='전체 여행 기간')
    total_days: int = Field(description='전체 여행 일수')
    concept: str = Field(description='전체 여행 콘셉트')

    daily_plans: list[DailyPlan] = Field(
        min_length=1,
        description='전체 여행 일수에 맞는 날짜별 여행 일정'
    )

    tips: list[str] = Field(
        min_length=3,
        max_length=5,
        description='여행 시 필요한 준비사항 및 주의사항'
    )

load_dotenv()
api_key = os.getenv('open_ai_key')

client = OpenAI(api_key=api_key)

def is_flagged(text:str) -> bool:
    try :
        moderation = client.moderations.create(
            model = 'omni-moderation-latest',
            input = text
        )
    except Exception as e:
        print(f'에러코드 : {e}')
        raise RuntimeError('모더레이션 체크 실패')

    return moderation.results[0].flagged

def read_safe_request(prompt:str) -> str:
    user_request = input(prompt).strip()
    if not user_request:
        raise ValueError('입력값이 없습니다. 다시 입력하세요.')

    if is_flagged(user_request):
        print('입력값이 위험한 내용입니다. 다시 입력하세요')
        raise SystemError(0)
    return user_request

try : 
    first_request = read_safe_request('원하는 여행지를 입력하세요.')
    print('첫번째 입력내용 안전검사 : 통과')
except Exception as e :
    print(f'에러코드 : {e}')

CACHE_POLICY_LINE = (
    "당신은 20년 경력의 전문 여행 가이드입니다. "
    "사용자가 입력한 여행지를 기준으로 효율적인 여행 일정을 구성하세요. "
    "관광지의 실제 위치와 이동 동선을 고려하여 추천하세요. "
    "관광지 간 이동시간은 5분 이상 1시간 이하로 구성하세요. "
    "이동시간과 교통비를 최소화할 수 있는 교통편을 추천하세요. "
    "관광지 주변의 실제 존재하는 맛집을 2~4개 추천하세요. "
    "확인되지 않은 관광지와 식당 정보를 임의로 생성하지 마세요. "
    "실시간으로 확인하지 못한 이동시간은 예상 시간으로 표시하세요. "
    "모든 답변은 한국어로 작성하세요. "
    "반드시 지정된 Pydantic JSON 스키마에 맞춰 반환하세요. "
    "JSON 이외의 불필요한 설명은 출력하지 마세요."
)

CACHE_REFERENCE = '\n'.join(f'공통설계기준 : {index:02d} : {CACHE_POLICY_LINE}' for index in range(1,26))


DEVELOPER_GUIDE = f'''
{CACHE_POLICY_LINE}

[역할]
당신은 20년 경력의 세계 여행 전문 가이드입니다.
사용자가 입력한 여행지를 기준으로 실제 여행자가
따라갈 수 있는 효율적인 여행 일정을 설계하세요.

[여행기간]
1. 사용자가 입력한 여행기간을 우선 적용하세요.
2. 여행기간이 없다면 2박 3일로 설정하세요.
3. 전체 여행 일수와 daily_plans의 개수를 일치시키세요.

[일정 구성]
1. 여행 일차별로 여행 테마를 설정하세요.
2. 각 날짜의 일정을 시간순으로 작성하세요.
3. 관광지 방문 시작 시간과 종료 시간을 구분하세요.
4. 관광지별 특징과 추천 이유를 작성하세요.
5. 이전 출발 장소와 다음 방문 장소를 연결하세요.
6. 불필요한 왕복 이동을 최소화하세요.
7. 관광지 간 이동시간은 가급적 5~60분으로 구성하세요.
8. 공항 이동 등 필요한 경우에는 60분을 초과할 수 있습니다.
9. 도착일과 출국일에는 무리한 일정을 구성하지 마세요.

[교통편]
1. 도보, 지하철, 버스, 택시 등을 추천하세요.
2. 이전 출발 장소를 반드시 명시하세요.
3. 이동시간은 예상 시간으로 표시하세요.

[맛집 추천]
1. 식사 시간에 해당하는 일정에 맛집을 추천하세요.
2. 관광지 주변의 맛집을 1~2개 추천하세요.
3. 식당 이름, 대표 메뉴, 예상 가격, 추천 이유를 작성하세요.
4. 예상 가격에는 현지 화폐 단위를 표시하세요.
5. 식사 시간이 아니라면 restaurants는 빈 리스트로 반환하세요.

[정보 정확성]
1. 실제 존재하는 관광지와 식당을 추천하세요.
2. 확인되지 않은 장소를 임의로 생성하지 마세요.
3. 가격과 이동시간은 예상 정보임을 명시하세요.
4. 확인하지 못한 영업시간은 확정적으로 작성하지 마세요.

[안전 정책]
1. 불법적이거나 위험한 활동은 추천하지 마세요.
2. 여행자의 안전과 편의성을 우선하세요.

[출력 규칙]
1. 모든 설명은 한국어로 작성하세요.
2. 관광지와 식당의 현지 명칭을 함께 작성하세요.
3. 지정된 TourPlan Pydantic 스키마를 준수하세요.
4. JSON 이외의 불필요한 설명은 출력하지 마세요.
'''.strip()


CACHE_KEY = 'lesson_planner_v1'

def build_cached_input(user_request:str) ->list[dict[str,object]]:
    '''고정 cach정보를 접두사로 붙여서, 사용자 input과 함께 전달 '''
    return [
        {
            'type':'message',
            'role':'developer',
            'content':[
                {
                    'type':'input_text',
                    'text':DEVELOPER_GUIDE,
                    'prompt_cache_breakpoint':{'mode':'explicit'},
                }
            ],

        },
        {
            'type':'message',
            'role':'user',
            'content':[
                {
                    'type':'input_text',
                    'text':user_request
                }
            ],
        },
    ]

def create_lesson_plan(user_request:str):
    '''요청을 , 구조화 수업안으로 생성 '''
    try:
        response = client.responses.parse(
            model = 'gpt-5.6',
            input = build_cached_input(user_request),
            text_format=TourPlan,
            max_output_tokens=6000,
            prompt_cache_key=CACHE_KEY,
        )
    except:
        raise RuntimeError('구조화된 수업안을 만들지 못했습니다.')

    plan = response.output_parsed
    if plan is None:
        raise RuntimeError('구조화된 수업안을 만들지 못했습니다.')
    return response,plan


def print_tour_plan(label: str, plan: TourPlan) -> None:

    print()
    print('=' * 65)
    print(f'[{label}]')
    print('=' * 65)

    print(f'여행 제목 : {plan.title}')
    print(f'여행 지역 : {plan.destination}')
    print(f'여행 기간 : {plan.duration}')
    print(f'여행 일수 : {plan.total_days}일')
    print(f'여행 테마 : {plan.concept}')

    # 날짜별 여행 일정
    for daily in plan.daily_plans:

        print()
        print('=' * 65)
        print(f'DAY {daily.day}. {daily.title}')
        print(f'주요 지역 : {daily.area}')
        print('=' * 65)

        # 시간별 관광지 일정
        for index, activity in enumerate(daily.activities, start=1):

            print()
            print(f'[{index}] {activity.start_time} ~ {activity.end_time}')
            print(f'관광 장소 : {activity.place}')
            print(f'장소 설명 : {activity.description}')
            print(f'출발 장소 : {activity.departure}')
            print(f'이동 수단 : {activity.transport}')
            print(f'이동 시간 : {activity.travel_time}')

            # 맛집이 있는 경우에만 출력
            if activity.restaurants:

                print()
                print('  [주변 추천 맛집]')

                for num, restaurant in enumerate(
                    activity.restaurants, start=1
                ):
                    print(f'  {num}. {restaurant.name}')
                    print(f'     대표 메뉴 : {restaurant.menu}')
                    print(f'     예상 가격 : {restaurant.price}')
                    print(f'     추천 이유 : {restaurant.reason}')

            print('-' * 65)

    # 여행 주의사항
    print()
    print('=' * 65)
    print('[여행 준비사항 및 TIP]')
    print('=' * 65)

    for index, tip in enumerate(plan.tips, start=1):
        print(f'{index}. {tip}')


def get_cache_metrics(response) -> tuple[int,int]:
    '''응답에서 캐시 읽어와 쓰기 토큰'''
    input_details = getattr(response.usage,'input_tokens_details',None)
    if input_details is None : 
        return 0,0
    cached_tokens = getattr(input_details,'cached_tokens',0) or 0
    cache_write_tokens = getattr(input_details,'cache_write_tokens',0) or 0
    return cached_tokens,cache_write_tokens

try:
    first_response,first_plan = create_lesson_plan(first_request)
except Exception as e:
    print(f'에러코드 : {e}')

print_tour_plan('첫번째 여행 계획안',first_plan)

first_cached_tokens,first_cache_write_tokens = get_cache_metrics(first_response)
print()
print('[ 첫번째 요청 캐시 사용량 ]')
print(f'캐시 읽기 토큰 : {first_cached_tokens}')
print(f'캐시 쓰기 토큰 : {first_cache_write_tokens}')

try:
    second_request = read_safe_request('\n두번째 가고싶은 여행지를 입력하세요')
    print('두번째 입력 안전 검사 : 통과')
    second_response,second_plan = create_lesson_plan(second_request)

except Exception as e:
    print(f'에러코드 : {e}')

print_tour_plan('두번째 여행계획',second_plan)

second_cached_tokens,second_cache_write_tokens = get_cache_metrics(second_response)
print()
print('[ 첫번째 요청 캐시 사용량 ]')
print(f'캐시 읽기 토큰 : {second_cached_tokens}')
print(f'캐시 쓰기 토큰 : {second_cache_write_tokens}')