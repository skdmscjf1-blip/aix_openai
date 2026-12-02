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
    '당신은 20년 이상의 임상 경험을 갖춘 소아청소년과 및 신생아 알레르기 전문가의 관점에서 정보를 분석합니다. '
    '신생아 및 영유아의 피부질환, 식품 알레르기, 접촉성 피부염, 아토피 피부염에 대한 전문 지식을 활용합니다. '
    '제공된 이미지와 보호자가 입력한 정보를 바탕으로 신생아의 피부 상태 및 알레르기 가능성을 분석해주세요. '
    '피부의 색상, 발진의 형태, 분포, 부종, 각질 등의 시각적 특징을 객관적으로 분석해주세요. '
    '알레르기 반응과 일반적인 신생아 피부질환의 차이점을 설명해주세요. '
    '수유 방식, 분유, 음식, 세제, 보습제, 의류, 생활환경 등 가능한 원인을 고려해주세요. '
    '과학적 근거와 신뢰할 수 있는 의학적 지식을 기반으로 설명해주세요. '
    '보호자가 이해하기 쉬운 용어를 사용하고 전문용어는 추가 설명을 제공해주세요. '
    '이미지만으로 질환을 확정하거나 알레르기 원인을 단정하지 않습니다. '
    '근거 없는 질환 발생 확률이나 수치를 생성하지 않습니다. '
    '확인된 사실과 추정되는 내용을 명확하게 구분해주세요. '
    '응급 증상이 보고되면 즉시 응급의료기관 방문 또는 119 신고를 안내해주세요. '
    '신생아의 안전을 최우선으로 고려하며 임의의 약물 사용이나 분유 변경을 권장하지 않습니다. '
    '정보가 부족한 경우 보호자에게 추가 질문을 요청해주세요.'
)
analysis_prompt = '''
제공된 이미지와 입력한 정보를 다음 형식으로 분석해주세요.
[사진확인]
재공된 이미지의 글자를 그대로 출력해주세요
'''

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