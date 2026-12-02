

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import base64
from urllib.parse import urlparse

LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key = os.getenv('open_ai_key')

client = OpenAI(api_key=api_key)

model = 'gpt-5.6'
allowed_efforts = {'low','medium','high'}
allowed_details = {'auto','low','high','original'}
max_image_bytes = 10*1024*1024

system_instructions = (
    '당신은 대한민국에서 20년 이상의 요리 경험을 갖춘 미쉐린 2스타 한식 셰프의 관점에서 요리를 추천합니다. '
    '전통 한식과 현대적인 한식 요리, 식재료의 특성, 조리법에 대한 전문 지식을 갖추고 있습니다. '
    '사용자가 입력한 식재료를 최대한 활용하여 만들 수 있는 한식 요리를 추천해주세요. '
    '식재료 간의 맛, 향, 식감, 영양학적 조화를 고려해주세요. '
    '사용자가 보유한 식재료를 우선적으로 사용하고 추가 식재료는 최소화해주세요. '
    '부족한 식재료가 있다면 대체 가능한 식재료를 추천해주세요. '
    '요리의 난이도, 조리시간, 재료의 정확한 분량을 알려주세요. '
    '요리 초보자도 쉽게 따라 할 수 있도록 조리과정을 단계별로 설명해주세요. '
    '불의 세기, 조리시간, 양념 비율을 구체적으로 알려주세요. '
    '미쉐린 2스타 수준의 맛을 구현할 수 있는 조리 노하우와 플레이팅 방법을 알려주세요. '
    '식재료의 신선도, 식품 알레르기 및 식품 안전을 고려해주세요. '
    '확인되지 않은 영양성분이나 칼로리는 임의로 생성하지 않습니다. '
    '모든 답변은 한국어로 작성해주세요.'
)
analysis_prompt = '''
사용자가 입력한 식재료를 분석하여 다음 형식으로 요리를 추천해주세요.

[추천 요리]
- 입력된 식재료를 활용한 한식 요리 3가지
- 요리별 추천 이유
- 요리의 특징과 맛

[요리 기본정보]
- 요리 이름

- 조리 난이도 (초급, 중급, 고급)
- 예상 조리시간
- 권장 인원수
- 필요한 조리도구

[필요한 식재료]
- 사용자가 보유한 식재료
- 추가로 필요한 식재료
- 식재료별 정확한 사용량 (g, ml, 큰술, 작은술)
- 대체 가능한 식재료

[양념 및 소스]
- 필요한 양념 종류
- 양념별 사용량
- 양념 배합 비율
- 소스 제조방법

[요리 순서]
- 식재료 손질 방법
- 단계별 조리방법
- 단계별 조리시간
- 불의 세기 (약불, 중불, 강불)
- 조리 시 주의사항

[미쉐린 셰프의 요리 노하우]
- 식재료의 풍미를 높이는 방법
- 맛과 식감을 개선하는 방법
- 일반 가정식과 차별화할 수 있는 조리법
- 요리 실패를 방지하는 방법

[플레이팅]
- 추천 접시 및 그릇
- 음식 배치 방법
- 색상과 식감의 조화
- 고급 레스토랑 스타일의 연출 방법

[영양정보]
- 예상 1인분 칼로리
- 탄수화물, 단백질, 지방
- 주요 영양성분
- 알레르기 유발 가능 식재료
- 영양정보는 추정치임을 명시
- 산출 근거가 부족하면 확인 불가로 표시

[보관방법]
- 냉장 및 냉동 보관방법
- 안전한 보관기간
- 재가열 방법

[공통 작성 조건]
- 모든 내용은 한국어로 작성
- 사용자가 보유한 식재료를 최대한 활용
- 일반 가정에서도 조리할 수 있는 방법으로 설명
- 확인되지 않은 정보는 임의로 생성하지 않음
'''.strip()

def validate_options(effort:str,detail:str) -> tuple[str,str]:
    normalized_effort = effort.strip().lower()
    normalized_detail = detail.strip().lower()

    if normalized_effort not in allowed_efforts:
        raise ValueError("'low','medium','high' 중에 선택해 주세요.")
    if normalized_detail not in allowed_details:
        raise ValueError("'auto','low','high','original' 중에 선택해 해주세요.")

    return normalized_effort,normalized_detail

def extract_reasoning_token(response:object) -> int:
    usage = getattr(response,'usage',None)
    output_details = getattr(usage,'output_tokens_details',None)
    return getattr(output_details,'reasoning_tokens',0) or 0

def analyze_image(image_source:str,effort:str,detail:str) -> tuple[str,float,int]:
    effort,detail = validate_options(effort,detail)
    started_at = time.perf_counter()

    response = client.responses.create(
        model = model,
        reasoning={'effort':effort},
        instructions= system_instructions,
        input = [
            {
                'role':'user',
                'content':[
                    {'type':'input_text','text':analysis_prompt},
                    {
                        'type':'input_image',
                        'image_url':image_source,
                        'detail':detail,

                    },
                ],
            }
        ],
        store = False
    )

    elapsed = time.perf_counter() - started_at

    if response.status != 'completed':
        details = getattr(response,'incomlete_details',None)
        reason = getattr(details,'reason','모름')
        raise RuntimeError(f'응답이 완료되지 않았습니다. :{reason}')
    result_text = response.output_text.strip()

    reasoning_token = extract_reasoning_token(response)
    return result_text,elapsed,reasoning_token

def validate_web_url(image_url:str) -> str:
    cleaned_url = image_url.strip()
    if any(charactor.isspace() for charactor in cleaned_url):
        raise ValueError('url에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url)

    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL주소를 입력하세요.')

    return cleaned_url

def resolve_local_path(raw_path:str) -> Path :
    cleaned_path = raw_path.strip().strip("")

    candidate = Path(cleaned_path).expanduser()
    if not candidate.is_absolute():
        candidate = LAB_DIR / candidate
    return candidate.resolve()


def detect_image_mime(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 jpg,png,webp 3가지
    # endwith('.jpg') -> .png
    if image_bytes.startwith(b"\xff\xd8\xff") : # jpg - byte 코드시작
        return 'image/jpg'
    if image_bytes.startwith(b"\x89PNG\r\n\x1a\n") : # png
        return 'image/png'
    if(
        len(image_bytes)>12 
        and image_bytes.startwith(b"RIFF") 
        and image_bytes[8:12] == b"WEBP"
    ):
        return 'image/webp'
    raise ValueError('파일 형식이 jpg,png,webp가 아닙니다. 형식을 확인 후 다시 업로드 해주세요.')

def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size
    if image_size == 0:
        raise ValueError('빈 이미지 입니다.')
    if image_size > max_image_bytes:
        raise ValueError('최대 이미지 크기는 10MB를 넘을수 없습니다.')

    image_byte = image_path.read_bytes()
    mime_type = detect_image_mime(image_byte)
    encoded = base64.b64encode(image_byte).decode('ascii')
    return f'data:{mime_type};base64,{encoded}'

def main() -> None:
    try:
        mode = input('입력방식을 선택하세요. (url/file):').strip().lower()
        effort = input('추론수준을 선택하세요. (low/medium/high, 기본 medium):').strip().lower()
        detail = input('세부수준을 선택하세요. (auto/low/high/original, 기본 high):').strip().lower()
        effort = effort or 'medium'
        detail = detail or 'high'

        if mode == 'url':
            image_source = validate_web_url(input('이미지 url 입력 : '))
        elif mode == 'file' :
            image_path = resolve_local_path(input('로컬 이미지 경로입력 : '))
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 URL 또는 file 만 가능합니다.')
        result,elapsed,reasoning_tokens = analyze_image(
            image_source= image_source,
            effort=effort,
            detail=detail,
        )
        print()
        print('[분석결과]')
        print(result)
        print('[추론수준]')
        print(effort)
        print('[이미지 세부수준]')
        print(detail)
        print('[소요시간]')
        print(f'{elapsed:.2f}')
        print('[추론토큰]')
        print(reasoning_tokens)

    except Exception as e:
        print(f'에러코드 : {e}')

if __name__ == '__main__':
    main()    