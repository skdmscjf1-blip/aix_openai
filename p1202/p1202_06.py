# 식재료 사진을 분석하여 한식 레시피를 Pydantic JSON으로 출력하는 프로그램
# 실행 흐름: main() → 이미지 입력 → 안전 검사 → analyze_image() → JSON 출력
# 설치: pip install -U openai pydantic python-dotenv
# .env 파일에 open_ai_key=본인의_API_KEY 설정




# =================================================================
# 1. 라이브러리 불러오기
# =================================================================
# 환경변수(API 키)를 읽기 위한 파이썬 기본 모듈입니다.
import os
# 프로그램이 실행되는 데 걸린 시간을 측정합니다.
import time
# 파일과 폴더의 경로를 편리하게 다룹니다.
from pathlib import Path
# .env 파일에 저장한 환경변수를 불러옵니다.
from dotenv import load_dotenv
# BaseModel은 데이터 구조를 만들고 Field는 각 항목의 설명과 조건을 지정합니다.
from pydantic import BaseModel, Field
# OpenAI API에 요청을 보내는 클라이언트를 가져옵니다.
from openai import OpenAI
# 이미지의 바이너리 데이터를 전송 가능한 문자열로 변환합니다.
import base64
# URL을 주소 구성 요소별로 나누어 검사합니다.
from urllib.parse import urlparse


# =================================================================
# 2. API 연결 및 기본 설정
# =================================================================
# __file__은 현재 파이썬 파일의 위치입니다. resolve()는 절대경로, parent는 상위 폴더를 구합니다.
LAB_DIR = Path(__file__).resolve().parent
# .env 파일의 설정을 환경변수로 읽습니다.
load_dotenv()
# open_ai_key라는 이름으로 저장된 API 키를 가져옵니다. 키를 화면에 출력하지 않습니다.
api_key = os.getenv('open_ai_key')

# API 키를 사용해 요청을 보낼 객체를 생성합니다.
client = OpenAI(api_key=api_key)

# 사용할 모델 이름입니다. 계정에서 해당 모델을 사용할 수 있어야 합니다.
model = 'gpt-5.6'
# 추론 수준으로 입력할 수 있는 값의 집합(set)입니다.
allowed_efforts = {'low','medium','high'}
# 이미지 분석 세부 수준으로 허용하는 값입니다.
allowed_details = {'auto','low','high'}
# 1KB = 1024바이트, 1MB = 1024KB이므로 최대 10MB로 제한합니다(로컬 파일 기준).
max_image_bytes = 10*1024*1024

# Pydantic 출력 구조: 작은 클래스부터 정의

# =================================================================
# 3. Pydantic 출력 구조 만들기
# =================================================================
# BaseModel을 상속하면 Pydantic이 데이터의 구조와 자료형을 검사합니다.
# Field의 description은 모델에게 각 항목에 무엇을 작성할지 알려줍니다.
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


# =================================================================
# 4. 셰프 역할 및 분석 프롬프트
# =================================================================
# 모델의 역할과 지켜야 할 행동 원칙입니다. 괄호 안의 연속된 문자열은 하나로 합쳐집니다.
system_instructions = (
    '당신은 대한민국에서 20년 이상의 요리 경험을 갖춘 미쉐린 2스타 한식 셰프의 관점에서 요리를 추천합니다. '
    '사진에서 확인되는 식재료를 우선 활용하고 추가 재료는 최소화해주세요. '
    '요리 초보자도 따라 할 수 있도록 재료 분량, 조리시간, 불의 세기를 구체적으로 설명해주세요. '
    '사진만으로 재료의 신선도, 소비기한, 실제 중량이나 알레르기 안전성을 확정하지 않습니다. '
    '식품 안전을 고려하고 필요한 주의사항은 조리 순서에 포함해주세요. '
    '모든 답변은 한국어로 작성해주세요.'
)

# 실제 이미지 분석 요청입니다. 삼중 따옴표는 여러 줄의 문자열을 작성할 때 사용합니다.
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


# =================================================================
# 5. 입력 옵션 검사 및 이미지 분석
# =================================================================
# 입력값 검사 함수입니다. -> tuple[str,str]는 문자열 두 개를 튜플로 반환한다는 뜻입니다.
def validate_options(effort:str,detail:str) -> tuple[str,str]:
    # strip()은 앞뒤 공백을 제거하고 lower()는 소문자로 변환합니다.
    normalized_effort = effort.strip().lower()
    normalized_detail = detail.strip().lower()

    # 허용된 값에 포함되지 않으면 ValueError를 발생시켜 잘못된 요청을 막습니다.
    if normalized_effort not in allowed_efforts:
        raise ValueError("'low','medium','high' 중에 선택해 주세요.")
    if normalized_detail not in allowed_details:
        raise ValueError("'auto','low','high' 중에 선택해 해주세요.")

    # 검사를 통과한 두 값을 호출한 곳으로 돌려줍니다.
    return normalized_effort,normalized_detail

# API 응답에서 추론에 사용한 토큰 수를 가져오는 함수입니다.
def extract_reasoning_token(response:object) -> int:
    # getattr(객체, 속성명, 기본값)은 속성이 없을 때 기본값을 반환합니다.
    usage = getattr(response,'usage',None)
    # 전체 사용량에서 출력 토큰의 상세 정보를 가져옵니다.
    output_details = getattr(usage,'output_tokens_details',None)
    # 추론 토큰 정보가 없거나 None이면 0을 반환합니다.
    return getattr(output_details,'reasoning_tokens',0) or 0

# 이미지 주소, 추론 수준, 세부 수준을 받아 분석 결과 객체, 소요시간, 추론 토큰을 반환합니다.
def analyze_image(image_source:str,effort:str,detail:str) -> tuple[RecipePlan,float,int]:
    # 함수를 호출하여 입력값을 검사하고 반환된 두 값을 각각 변수에 저장합니다.
    effort,detail = validate_options(effort,detail)
    # 정밀한 시간 측정을 시작합니다. 현재 시각 표시가 아니라 경과시간 계산용입니다.
    started_at = time.perf_counter()

    # parse()는 모델의 응답을 지정한 Pydantic 구조로 변환할 수 있는 메서드입니다.
    response = client.responses.parse(
        # 위에서 설정한 모델을 사용합니다.
        model = model,
        # 모델에 사용할 추론 수준을 전달합니다.
        reasoning={'effort':effort},
        # 셰프 역할과 행동 원칙을 전달합니다.
        instructions= system_instructions,
        # 텍스트 요청과 이미지 데이터를 하나의 사용자 메시지로 전달합니다.
        input = [
            {
                # 메시지를 보낸 역할을 사용자로 지정합니다.
                'role':'user',
                # content 리스트 안에 텍스트와 이미지 두 종류의 입력을 담습니다.
                'content':[
                    # 텍스트 입력에는 앞에서 작성한 분석 프롬프트를 넣습니다.
                    {'type':'input_text','text':analysis_prompt},
                    {
                        # 이 항목은 이미지 입력임을 나타냅니다.
                        'type':'input_image',
                        # 웹 이미지 URL 또는 Base64 데이터 URL을 전달합니다.
                        'image_url':image_source,
                        # 이미지 분석 세부 수준을 지정합니다.
                        'detail':detail,

                    },
                ],
            }
        ],
        # 핵심: 최종 출력 구조를 RecipePlan으로 지정해야 output_parsed에서 Pydantic 객체를 받을 수 있습니다.
        text_format=RecipePlan,
        # Responses API에서 응답 저장 옵션을 끕니다. 모든 서비스 로그 보관을 없앤다는 뜻은 아닙니다.
        store = False
    )

    # 종료 시점에서 시작 시점을 빼면 소요시간(초)이 됩니다.
    elapsed = time.perf_counter() - started_at

    # 응답이 정상 완료되지 않았으면 결과를 사용하지 않습니다.
    if response.status != 'completed':
        # 미완료 원인에 관한 상세 정보를 가져옵니다.
        details = getattr(response,'incomplete_details',None)
        # 상세 정보가 없으면 기본값인 모름을 사용합니다.
        reason = getattr(details,'reason','모름')
        raise RuntimeError(f'응답이 완료되지 않았습니다. :{reason}')
    # 구조화된 Pydantic 결과 객체를 가져옵니다. 일반 문자열과 다릅니다.
    result = response.output_parsed
    # 응답이 거절되거나 구조화된 결과가 없을 때 오류를 발생시킵니다.
    if result is None:
        raise RuntimeError('구조화된 요리 추천 결과가 없습니다.')

    # 앞에서 만든 함수로 추론 토큰 수를 가져옵니다.
    reasoning_token = extract_reasoning_token(response)
    # 결과 객체, 경과시간, 토큰 수를 한 번에 반환합니다.
    return result,elapsed,reasoning_token


# =================================================================
# 6. URL과 로컬 이미지 파일 처리
# =================================================================
# 사용자가 입력한 웹 이미지 주소의 기본 형식을 검사합니다. 실제 이미지 존재 여부까지 확인하지는 않습니다.
def validate_web_url(image_url:str) -> str:
    # 주소 앞뒤의 공백을 제거합니다.
    cleaned_url = image_url.strip()
    # any()는 주소 내부에 공백 문자가 하나라도 있으면 True를 반환합니다.
    if any(charactor.isspace() for charactor in cleaned_url):
        raise ValueError('url에는 공백을 포함할 수 없습니다.')

    # URL을 scheme(https 등), netloc(서버 주소) 등으로 분리합니다.
    parsed = urlparse(cleaned_url)

    # http 또는 https가 아니거나 서버 주소가 없으면 오류 처리합니다.
    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL주소를 입력하세요.')

    # 검사를 통과한 주소를 반환합니다.
    return cleaned_url

# 입력한 이미지 파일 경로를 절대경로로 바꾸는 함수입니다.
def resolve_local_path(raw_path:str) -> Path :
    # 파일을 터미널에 끌어 놓을 때 붙을 수 있는 앞뒤 따옴표와 공백을 제거합니다.
    cleaned_path = raw_path.strip().strip('"').strip("'")

    # 문자열을 Path 객체로 바꾸고 ~가 있으면 사용자 홈 폴더로 확장합니다.
    candidate = Path(cleaned_path).expanduser()
    # 상대경로라면 현재 소스코드가 있는 폴더를 기준으로 연결합니다.
    if not candidate.is_absolute():
        candidate = LAB_DIR / candidate
    # 정리된 절대경로를 반환합니다.
    return candidate.resolve()


# 파일 이름이 아니라 실제 파일 앞부분의 바이트(파일 시그니처)로 이미지 종류를 구분합니다.
def detect_image_mime(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 jpg,png,webp 3가지
    # endwith('.jpg') -> .png
    # JPEG 파일의 시작 바이트인지 검사합니다. b는 바이트 자료형을 의미합니다.
    if image_bytes.startswith(b"\xff\xd8\xff") : # jpg - byte 코드시작
        return 'image/jpeg'
    # PNG 파일의 고유한 시작 바이트인지 검사합니다.
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n") : # png
        return 'image/png'
    # WebP는 RIFF로 시작하고 8~11번째 바이트에 WEBP가 있는지 검사합니다.
    if(
        len(image_bytes)>12 
        and image_bytes.startswith(b"RIFF") 
        and image_bytes[8:12] == b"WEBP"
    ):
        return 'image/webp'
    # 지원하는 형식에 해당하지 않으면 오류를 발생시킵니다. 전체 이미지 손상 여부를 검사하는 것은 아닙니다.
    raise ValueError('파일 형식이 jpg,png,webp가 아닙니다. 형식을 확인 후 다시 업로드 해주세요.')

# 로컬 이미지 파일을 API에 전달할 수 있는 Base64 데이터 URL로 변환합니다.
def to_data_url(image_path:Path) -> str:
    # stat().st_size는 파일의 크기를 바이트 단위로 가져옵니다.
    image_size = image_path.stat().st_size
    # 파일 크기가 0이면 빈 파일이므로 분석하지 않습니다.
    if image_size == 0:
        raise ValueError('빈 이미지 입니다.')
    # 설정한 최대 크기인 10MB를 초과하면 분석하지 않습니다.
    if image_size > max_image_bytes:
        raise ValueError('최대 이미지 크기는 10MB를 넘을수 없습니다.')

    # 이미지 파일의 내용을 바이트로 읽습니다.
    image_byte = image_path.read_bytes()
    # 앞에서 만든 함수로 JPEG, PNG, WebP 중 어떤 형식인지 확인합니다.
    mime_type = detect_image_mime(image_byte)
    # 바이트를 Base64로 변환한 뒤 decode()로 문자열을 만듭니다. Base64는 암호화가 아닙니다.
    encoded = base64.b64encode(image_byte).decode('ascii')
    # f-string으로 이미지 종류와 Base64 문자열을 합쳐 데이터 URL을 반환합니다.
    return f'data:{mime_type};base64,{encoded}'

# 이미지 모더레이션: 위험한 이미지이면 분석을 중단

# =================================================================
# 7. 이미지 모더레이션
# =================================================================
# 이미지가 안전 정책상 차단 대상인지 검사합니다. 식재료의 신선도나 식품 안전을 검사하는 기능은 아닙니다.
def is_flagged(image_source: str) -> bool:
    # 이미지 모더레이션 API에 요청을 보냅니다.
    moderation = client.moderations.create(
        model='omni-moderation-latest',
        input=[{'type': 'image_url', 'image_url': {'url': image_source}}]
    )
    # 첫 번째 검사 결과의 flagged 값(True 또는 False)을 반환합니다.
    return moderation.results[0].flagged



# =================================================================
# 8. 프로그램 실행 및 결과 출력
# =================================================================
# 프로그램의 전체 실행 순서를 관리하는 함수입니다. -> None은 반환값이 없다는 뜻입니다.
def main() -> None:
    # try 안의 코드를 실행하다 오류가 발생하면 아래 except로 이동합니다.
    try:
        # 웹 주소(url) 또는 로컬 파일(file) 중 입력 방식을 선택합니다.
        mode = input('입력방식을 선택하세요. (url/file):').strip().lower()
        # 사용자가 원하는 추론 수준을 입력받습니다.
        effort = input('추론수준을 선택하세요. (low/medium/high, 기본 medium):').strip().lower()
        # 이미지 분석 세부 수준을 입력받습니다.
        detail = input('세부수준을 선택하세요. (auto/low/high, 기본 high):').strip().lower()
        # 아무것도 입력하지 않고 Enter를 누르면 medium을 기본값으로 사용합니다.
        effort = effort or 'medium'
        # 세부 수준을 입력하지 않으면 high를 기본값으로 사용합니다.
        detail = detail or 'high'

        # URL 방식이면 주소를 입력받고 기본 형식을 검사합니다.
        if mode == 'url':
            image_source = validate_web_url(input('이미지 url 입력 : '))
        # 파일 방식이면 이미지 경로를 확인한 후 Base64 데이터 URL로 변환합니다.
        elif mode == 'file' :
            image_path = resolve_local_path(input('로컬 이미지 경로입력 : '))
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 URL 또는 file 만 가능합니다.')
        # 모더레이션 결과가 True이면 분석 API를 호출하지 않고 중단합니다.
        if is_flagged(image_source):
            raise ValueError('안전 검사에서 차단된 이미지입니다.')
        # 분석 함수를 호출하고 반환된 세 값을 각각 변수에 저장합니다.
        result,elapsed,reasoning_tokens = analyze_image(
            image_source= image_source,
            effort=effort,
            detail=detail,
        )
        print()
        print('[분석결과]')
        # Pydantic 객체를 JSON 문자열로 바꿉니다. indent=2는 들여쓰기 두 칸으로 보기 좋게 출력합니다.
        print(result.model_dump_json(indent=2))
        # 빈 리스트는 사진에서 재료를 식별하지 못했다는 뜻으로 안내합니다.
        if not result.recipes:
            print("식재료를 확인하기 어렵습니다. 재료가 잘 보이는 사진을 입력해주세요.")
        print('[추론수준]')
        print(effort)
        print('[이미지 세부수준]')
        print(detail)
        print('[소요시간]')
        # 소요시간을 소수점 둘째 자리까지 출력합니다.
        print(f'{elapsed:.2f}')
        print('[추론토큰]')
        print(reasoning_tokens)

    # 실행 중 발생한 예외를 e에 담아 오류 내용을 출력합니다.
    except Exception as e:
        print(f'에러코드 : {e}')

# 이 파일을 직접 실행할 때만 main()을 호출합니다. 다른 파일에서 import할 때는 자동 실행하지 않습니다.
if __name__ == '__main__':
    main()    
