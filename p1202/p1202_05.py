import os
import time
from pathlib import Path
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from openai import OpenAI
import base64
from urllib.parse import urlparse

LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key = os.getenv('open_ai_key')
# print(api_key)
client = OpenAI(api_key=api_key)

model = 'gpt-5.6'
allowed_efforts = {'low','medium','high'}
allowed_details = {'auto','low','high'}
max_image_bytes = 10*1024*1024

# Pydantic 출력 구조: 작은 클래스부터 정의
class Recipe(BaseModel):
    # str은 문자열 한 개입니다. 예: "계란볶음밥"
    title: str = Field(description='요리 제목')

    # list[str]은 문자열 여러 개를 담는 리스트입니다.
    # 예: ["계란 2개", "밥 200g", "추가 재료: 식용유 1큰술"]
    ingredients: list[str] = Field(description='필요한 재료와 양념 및 사용량')

    # 손질부터 완성까지 걸리는 예상 시간입니다. 예: "15분"
    cooking_time: str = Field(description='전체 요리 소요시간')

    # 조리 방법을 순서대로 저장합니다. 예: ["대파 썰기", "계란 익히기"]
    steps: list[str] = Field(description='단계별 요리 순서, 불의 세기 및 시간')


# Recipe는 요리 한 가지, RecipePlan은 전체 요리 추천 목록입니다.
class RecipePlan(BaseModel):
    # list[Recipe]는 위에서 만든 Recipe 객체를 여러 개 담는 리스트입니다.
    # max_length=3은 최대 3개라는 뜻입니다. 재료를 식별할 수 없으면 빈 리스트도 가능합니다.
    recipes: list[Recipe] = Field(
        max_length=3,
        description='사진 속 재료를 활용한 한식 요리 최대 3가지 추천'
    )
system_instructions = (
    '당신은 대한민국에서 20년 이상의 요리 경험을 갖춘 미쉐린 2스타 한식 셰프의 관점에서 요리를 추천합니다. '
    '사진에서 확인되는 식재료를 우선 활용하고 추가 재료는 최소화해주세요. '
    '요리 초보자도 따라 할 수 있도록 재료 분량, 조리시간, 불의 세기를 구체적으로 설명해주세요. '
    '사진만으로 재료의 신선도, 소비기한, 실제 중량이나 알레르기 안전성을 확정하지 않습니다. '
    '식품 안전을 고려하고 필요한 주의사항은 조리 순서에 포함해주세요. '
    '모든 답변은 한국어로 작성해주세요.'
)
analysis_prompt = '''
이미지 속 식재료를 분석하여 다음 형식으로 한식 요리를 추천해주세요.

[요리추천]
- 사진 속 식재료를 활용한 한식 요리 최대 3가지

[요리제목]
- 추천하는 한식 요리 이름

[요리재료]
- 필요한 식재료와 양념 및 레시피 기준 사용량
- 사진에서 확인되지 않은 재료와 양념은 추가 재료로 표시

[요리시간]
- 재료 손질부터 완성까지 예상 소요시간

[요리순서]
- 식재료 손질 및 단계별 조리 방법
- 불의 세기, 조리시간 및 필요한 식품 안전 주의사항
- 초보자도 이해하기 쉽게 설명

별도 요청이 없으면 2인분 기준으로 작성해주세요.
사진에서 확인되지 않은 재료를 보유한 것으로 단정하지 마세요.
식재료를 식별할 수 없다면 recipes를 빈 리스트로 반환해주세요.
모든 내용은 한국어로 작성해주세요.
'''.strip()

def validate_options(effort:str,detail:str) -> tuple[str,str]:
    normalized_effort = effort.strip().lower()
    normalized_detail = detail.strip().lower()

    if normalized_effort not in allowed_efforts:
        raise ValueError("'low','medium','high' 중에 선택해 주세요.")
    if normalized_detail not in allowed_details:
        raise ValueError("'auto','low','high' 중에 선택해 주세요.")

    return normalized_effort,normalized_detail

def extract_reasoning_token(response:object) -> int:
    usage = getattr(response,'usage',None)
    output_details = getattr(usage,'output_tokens_details',None)
    return getattr(output_details,'reasoning_tokens',0) or 0

def analyze_image(image_source:str,effort:str,detail:str) -> tuple[RecipePlan,float,int]:
    effort,detail = validate_options(effort,detail)
    started_at = time.perf_counter()

    response = client.responses.parse(
        model = model,
        reasoning= {'effort':effort},
        instructions = system_instructions,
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
    text_format=RecipePlan,
    store = False
    )
    elapsed = time.perf_counter() - started_at

    if response.status != 'completed':
        details = getattr(response,'incomplete_details',None)
        reason = getattr(details,'reason','모름')
        raise RuntimeError(f'응답이 완료되지 않았습니다. : {reason}')
    result = response.output_parsed

    if result is None:
        raise RuntimeError('구조화된 요리 추천 결과가 없습니다.')

    reasoning_token = extract_reasoning_token(response)
    return result,elapsed,reasoning_token

def validate_web_url(image_url:str) -> str:
    cleaned_url = image_url.strip()
    if any(charactor.isspace() for charactor in cleaned_url):
        raise ValueError('URL에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url)

    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL주소를 입력하세요.')

    return cleaned_url

def resolve_local_path(raw_path:str) -> Path:
    cleaned_path = raw_path.strip().strip('"').strip("'")

    candidate = Path(cleaned_path).expanduser()
    if not candidate.is_absolute():
        candidate = LAB_DIR / candidate
    return candidate.resolve()

def detect_image_mime(image_bytes):
    if image_bytes.startswith(b"\xff\xd8\xff") : # jpg - byte 코드시작
            return 'image/jpeg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n") : # png
        return 'image/png'
    if(
        len(image_bytes)>12 
        and image_bytes.startswith(b"RIFF") 
        and image_bytes[8:12] == b"WEBP"
    ):
        return 'image/webp'
    raise ValueError('파일 형식이 jpg,png,webp가 아닙니다. 형식을 확인 후 다시 업로드 해주세요.')

def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size
    if image_size == 0:
        raise ValueError('빈 이미지 입니다')
    if image_size > max_image_bytes:
        raise ValueError ('최대 이미지 크기는 10mb를 넘을수 없습니다.')

    image_byte = image_path.read_bytes()
    mime_type = detect_image_mime(image_byte)
    encoded = base64.b64encode(image_byte).decode('ascii')
    return f'data:{mime_type};base64,{encoded}'

def is_flagged(image_source:str) -> bool:
    moderation = client.moderations.create(
        model = 'omni-moderation-latest',
        input = [{'type':'image_url','image_url':{'url':image_source}}]
    )
    return moderation.results[0].flagged

def main() -> None:
    try:
        mode = input('입력방식을 선택하세요. (url/file):').strip().lower()
        effort = input('추론수준을 선택하세요. (low/medium/high 기본 medium):').strip().lower()
        detail = input('세부수준을 선택하세요. (auto/low/high 기본 high):').strip().lower()

        effort = effort or 'medium'
        detail = detail or 'high'

        if mode == 'url':
            image_source = validate_web_url(input('이미지 url 입력 : '))

        elif mode == 'file':
            image_path = resolve_local_path(input('로컬 이미지 경로입력 : '))
            image_source = to_data_url(image_path)

        else:
            raise ValueError('입력방식은 URL 또는 file 만 가능합니다.')

        result, elapsed, reasoning_tokens = analyze_image(
            image_source=image_source,
            effort=effort,
            detail=detail,
        )

        print()
        print('[분석결과]')

        for index, recipe in enumerate(result.recipes, start=1):

            print('=' * 60)
            print(f'[추천 요리 {index}]')
            print('=' * 60)

            print('\n[요리제목]')
            print(recipe.title)

            print('\n[요리재료]')
            for ingredient in recipe.ingredients:
                print(f'- {ingredient}')

            print('\n[요리시간]')
            print(recipe.cooking_time)

            print('\n[요리순서]')
            for num, step in enumerate(recipe.steps, start=1):
                print(f'{num}. {step}')

            print()

        print('=' * 60)
        print('[추론수준]')
        print(effort)

        print('[이미지 세부수준]')
        print(detail)

        print('[소요시간]')
        print(f'{elapsed:.2f}초')

        print('[추론토큰]')
        print(reasoning_tokens)

    except Exception as e:
        print(f'에러코드 : {e}')


if __name__ == '__main__':
    main()
    