# 경주에 대한 여행포스터를 생성하시오.
# 파일이름은 직접 입력.
# 사이즈도 직접 입력

import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI,OpenAIError

import base64
import binascii
from io import BytesIO
from PIL import Image,UnidentifiedImageError

OUTPUT_DIR = Path(__file__).resolve().parent/'tour'

load_dotenv()
api_key = os.getenv('open_ai_key')

client = OpenAI(api_key=api_key)

model = 'gpt-image-2'
image_size = '1024x1536'
EXPECTED_SIZE = (1024,1536)
image_quality = 'medium'
base_image_path = OUTPUT_DIR/'tour_gyeongju.png'
poster_prompt = '''
당신은 세계적인 여행 광고 전문 그래픽 디자이너입니다.
대한민국 경상북도 경주의 아름다움을 소개하는
고급스러운 여행 홍보 포스터를 제작해주세요.

[제작 목적]
- 국내외 관광객의 경주 여행을 유도하는 관광 홍보 포스터
- 천년의 역사와 현대적인 감성이 공존하는 분위기 표현

[주요 이미지]
- 첨성대와 아름다운 꽃밭
- 불국사의 전통적인 건축물
- 동궁과 월지의 아름다운 야경
- 대릉원의 푸른 잔디와 고분
- 황리단길의 감성적인 한옥 거리

[디자인 스타일]
- 프리미엄 여행 잡지 표지 스타일
- 사실적이고 아름다운 풍경 사진
- 영화처럼 감각적인 조명과 색감
- 따뜻한 황금빛 노을과 자연스러운 녹색 계열
- 한국 전통의 아름다움과 현대적인 디자인의 조화
- 깔끔한 레이아웃과 충분한 여백
- 각 관광지는 자연스럽게 구분하여 배치

[포스터 문구]
메인 제목: 경주
영문 제목: GYEONGJU
메인 슬로건: 천년의 시간을 걷다
영문 슬로건: A Journey Through a Thousand Years
하단 문구: 대한민국, 경주에서 만나는 특별한 순간

[이미지 제작 조건]
- 세로형 여행 포스터
- 가로세로 비율 2:3
- 선명하고 고급스러운 이미지
- 한글과 영어 문구의 정확한 표현
- 실제 관광지의 건축물과 특징을 충실하게 반영
- 불필요한 문자, 로고, 워터마크 제외
- 과도한 장식과 복잡한 디자인 제외
- 포스터 전체의 색감과 분위기를 일관되게 유지

실제 관광 홍보에 활용할 수 있는 완성도 높은
여행 포스터를 생성해주세요.
'''.strip()

def decode_png(image_base64:str|None,expected_size:tuple[int,int]) -> bytes:
    if not image_base64:
        raise ValueError('이미지가 없습니다. 확인하시기 바랍니다.')

    try:
        image_bytes = base64.b64decode(image_base64,validate=True)
    except Exception as e :
        print(f'에러코드 : {e}')

    try : 
        with Image.open(BytesIO(image_bytes)) as image:
            image.load()
            if image.format != 'PNG':
                raise ValueError('반환된 이미지가 PNG 형식이 아닙니다.')
            if image.size != expected_size:
                raise ValueError(f'반환 이미지 크기가 다릅니다 : {image.size}')
    except Exception as e :
        print(f'에러코드 : {e}')

    return image_bytes

def generate_poster() -> Path :
    started_at = time.perf_counter()
    result = client.images.generate(
        model = model,
        prompt= poster_prompt,
        size = image_size,
        quality= image_quality,
        output_format='png',
    )

    image_item = result.data[0] if result.data else None

    image_base64 = getattr(image_item,'b64_json',None)
    image_bytes = decode_png(image_base64,EXPECTED_SIZE)

    OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
    base_image_path.write_bytes(image_bytes)
    finished_at = time.perf_counter() - started_at

    print(f'생성파일 : {base_image_path.resolve()}')
    print(f'이미지 크기 : {image_size}')
    print(f'생성 품질 : {image_quality}')
    print(f'소요시간 : {finished_at}')

    return base_image_path

def main() -> None :
    try :
        generate_poster()
    except Exception as e:
        print(f'에러코드 : {e}')

if __name__ == '__main__':
    main()