# 여행장소사진
# 육아기록지, 병상기록지 , 범죄현장, 부동산 계약서
# 이미지 분석 프로그램을 구현하시오.
# system_instructions


# 이미지를 다음 형식으로 분석해 주세요.
# [여행지 장소]
# [사진설명]
# [여행지 추가정보]
# [간단하게 여행장소 히스토리]
# [여행지 장소 근처 맛집추천]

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
    '당신은 야놀자에서 20년 이상 근무한 여행관광지 추천 전문가입니다. '
    '국내외 관광지, 숙박시설, 교통편, 음식, 역사 및 문화에 대한 전문 지식을 갖추고 있습니다. '
    '이미지를 분석하여 여행객에게 유용한 여행정보를 제공해주세요. '
    '야놀자의 숙박 및 관광상품 예약으로 자연스럽게 연결될 수 있는 정보를 제공해주세요. '
    '객관적인 사실과 추정되는 정보를 명확하게 구분해주세요. '
    '이미지에서 보이지 않는 내용이나 사람의 신원, 감정, 건강 상태 같은 민감한 속성을 추측하지 않습니다. '
    '확인할 수 없는 정보는 임의로 생성하지 않고 확인 불가라고 표시해주세요.'
)
analysis_prompt = '''
이미지를 분석하여 다음 형식으로 여행정보를 제공해주세요.
[여행지 장소]
- 여행지의 공식 명칭
- 여행지가 위치한 국가, 도시, 지역
- 여행지의 대표적인 랜드마크
- 여행지 유형 (자연경관, 역사유적, 도시관광, 휴양지 등)
- 장소를 정확하게 식별할 수 없다면 예상 후보 3개 이내
- 장소를 판단한 시각적 근거와 식별 신뢰도 (높음, 중간, 낮음)

[사진설명]
- 이미지에 보이는 주요 건축물, 자연환경, 시설물
- 사진의 전체적인 풍경과 분위기
- 여행객이 해당 장소에서 경험할 수 있는 관광 요소
- 사진에서 확인할 수 있는 특징적인 요소
- 사진 촬영 명소로서의 특징
- 이미지에서 직접 확인되는 사실과 추정 정보를 구분

[여행지 추가정보]
- 해당 여행지를 방문하기 좋은 계절과 이유
- 추천 방문 시간대
- 추천 관광 소요시간
- 주요 관광 및 체험 활동 3가지
- 해당 여행지의 교통편 및 접근방법
- 입장료 및 운영시간 (확인 가능한 경우)
- 주변 추천 관광지 3곳
- 추천 여행객 유형 (가족, 커플, 친구, 혼자 여행 등)
- 주변 숙박시설 추천 지역 및 숙박 유형
- 여행 시 주의사항 및 준비물

[간단하게 여행장소 히스토리]
- 여행지의 역사적 배경과 유래
- 해당 장소가 유명해진 이유
- 역사적, 문화적 의미
- 여행객이 알아두면 좋은 흥미로운 이야기
- 전체 내용을 200자 이상 400자 이내로 작성
- 확인되지 않은 역사적 사실은 작성하지 않음

[여행지 장소 근처 맛집추천]
- 해당 지역의 대표적인 음식 3가지
- 여행지 주변의 실제 존재하는 맛집 최대 3곳
- 음식점 이름 및 위치
- 대표 메뉴
- 예상 1인당 식사 비용
- 여행지에서 음식점까지의 거리 및 이동시간
- 음식점별 추천 이유
- 정확한 정보를 확인할 수 없다면 확인 불가로 표시
- 실제 존재 여부가 불확실한 음식점은 추천하지 않음

[공통 작성 조건]
- 모든 내용은 한국어로 작성
- 비용은 현지 통화 기준으로 작성
- 여행객이 이해하기 쉬운 표현 사용
- 객관적인 사실과 추정 정보를 구분
- 확인되지 않은 가격, 거리, 운영시간은 임의로 생성하지 않음
- 여행지 식별이 불가능하면 추가 사진을 요청
- 불필요한 설명을 줄이고 핵심 정보를 중심으로 작성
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