# 이미지분석 - 이미지를 업로드 해서 어떤 이미지인지 분석하는 프로그램 구현
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import base64
from urllib.parse import urlparse
import binascii
from io import BytesIO
from PIL import Image,UnidentifiedImageError


OUTPUT_DIR = Path(__file__).resolve().parent/'tour'
base_image_path = OUTPUT_DIR/'tour_gyeongju1.png'
# 1. 파일 불러오기
OUTPUT_DIR = Path(__file__).resolve().parent/'tour'
LAB_DIR = Path(__file__).resolve().parent
load_dotenv()
api_key = os.getenv('open_ai_key')

# 2. client생성
client = OpenAI(api_key=api_key)

#---------------------------------------------------------------------------
# 모델전달 설정

model = 'gpt-5.6'
image_model = 'gpt-image-2'
allowed_efforts = {'low','medium','high'}               #이미지 품질
allowed_details = {'auto','low','high','original'}      # 이미지분석 난이도
max_image_bytes = 10*1024*1024                          # 업로드 이미지 크기 10MB

system_instructions = (
    "당신은 20년 경력의 전문 여행 가이드입니다. "
    "사용자가 입력한 여행지 사진을 기준으로 효율적인 여행 일정을 구성하세요. "
    "관광지의 실제 위치와 이동 동선을 고려하여 추천하세요. "
    "관광지 간 이동시간은 5분 이상 1시간 이하로 구성하세요. "
    "이동시간과 교통비를 최소화할 수 있는 교통편을 추천하세요. "
    "관광지 주변의 실제 존재하는 맛집을 2~4개 추천하세요. "
    "확인되지 않은 관광지와 식당 정보를 임의로 생성하지 마세요. "
    "실시간으로 확인하지 못한 이동시간은 예상 시간으로 표시하세요. "
    "JSON의 모든 Key와 Value는 한국어로 작성하세요. "
    "영어로 된 항목 이름을 사용하지 마세요. "
    "중첩된 JSON 내부의 모든 Key도 한국어로 작성하세요. "
)

poster_prompt = '''
당신은 20년 경력의 여행 광고 전문 그래픽 디자이너입니다.

전달받은 여행지 분석 결과를 바탕으로
고급스러운 맞춤형 여행 포스터를 제작하세요.

[포스터 구성]
- 여행지 국가 및 도시 이름
- 여행 제목 및 추천 여행기간
- 대표 관광지 이미지
- 날짜별 핵심 여행 일정
- 관광지 간 추천 이동 동선
- 추천 교통편 및 예상 이동시간
- 대표 맛집 및 추천 음식

[디자인 스타일]
- 프리미엄 여행 잡지 스타일
- 사실적인 관광지 풍경
- 영화처럼 감각적인 색감과 조명
- 관광지별 특징을 반영한 디자인
- 깔끔한 레이아웃과 충분한 여백
- 여행 일정이 한눈에 들어오는 구성

[제작 조건]
- 세로형 여행 포스터
- 가로세로 비율 2:3
- 모든 주요 문구는 한국어로 작성
- 분석 결과에 없는 관광지와 맛집은 추가하지 않음
- 불확실한 정보는 확정된 사실처럼 표현하지 않음
- 불필요한 로고 및 워터마크 제외
- 너무 많은 문구를 사용하지 말고 핵심 내용만 표현

전달받은 분석 결과를 충실하게 반영하여
완성도 높은 여행 일정 포스터를 제작하세요.
'''.strip()

analysis_prompt = '''
첨부된 여행지 이미지를 분석하여 다음 단계에 따라
효율적인 맞춤형 여행 일정을 생성하세요.

[1단계 : 이미지 분석]
- 이미지에 나타난 건축물, 자연환경, 문화재, 간판 등을 분석하세요.
- 이미지 속 국가, 지역, 도시, 관광지 이름을 파악하세요.
- 관광지의 역사적, 문화적 특징을 분석하세요.
- 정확한 위치를 파악하기 어렵다면 추정 지역으로 표시하세요.
- 이미지에 나타나지 않은 정보를 사실처럼 단정하지 마세요.

[2단계 : 주변 관광지 분석]
- 이미지 속 관광지를 중심으로 주변 관광지를 조사하세요.
- 실제 존재하는 관광지를 2~4개 추천하세요.
- 관광지별 특징과 추천 이유를 설명하세요.
- 관광지 간 이동거리와 이동시간을 고려하세요.

[3단계 : 여행 일정 구성]
- 여행지의 특징을 반영한 여행 제목을 생성하세요.
- 관광지의 규모와 개수를 고려하여 적절한 여행기간을 추천하세요.
- 출발지에서 다음 관광지까지 효율적인 이동 순서를 구성하세요.
- 불필요하게 같은 경로를 반복하지 않도록 구성하세요.
- 관광지별 예상 체류시간을 고려하세요.

[4단계 : 교통편 분석]
- 도보, 버스, 지하철, 택시, 자가용 중 적절한 교통편을 추천하세요.
- 관광지 간 이동시간은 가능한 5분 이상 60분 이하로 구성하세요.
- 이동시간과 교통비를 종합적으로 고려하세요.
- 실시간으로 확인하지 못한 이동시간은 예상 시간으로 표시하세요.

[5단계 : 맛집 추천]
- 관광지 주변의 실제 존재하는 맛집을 2~4개 추천하세요.
- 해당 지역의 대표 음식과 특색 있는 음식을 우선 추천하세요.
- 식당 이름, 대표 메뉴, 관광지와의 접근성을 고려하세요.
- 존재 여부가 불확실한 식당은 추천하지 마세요.

[6단계 : 최종 결과 검증]
- 관광지와 식당 정보에 중복이 없는지 확인하세요.
- 여행 일정과 이동 동선이 현실적으로 가능한지 확인하세요.
- 확인된 정보와 추정 정보를 구분하세요.
- 지정된 Pydantic JSON 스키마에 정의된 항목만 반환하세요.
- 모든 결과는 한국어로 작성하세요.
[출력 형식]
- JSON의 모든 Key와 Value를 한국어로 작성하세요.
- 영어 항목 이름을 사용하지 마세요.
- 중첩된 JSON 내부에도 동일한 규칙을 적용하세요.
'''.strip()

def decode_png(image_base64:str|None,expected_size:tuple[int,int]) -> bytes:
    return base64.b64decode(image_base64,validate=True)

#-------------------------------------------------------------------------------
# 사용자 입력 체크
def validate_options(effort:str,detail:str) -> tuple[str,str]:
    normalized_effort = effort.strip().lower() # 'low','medium','high', 'LOW',MEDIUM'
    normalized_detail = detail.strip().lower()
    
    if normalized_effort not in allowed_efforts :
        raise ValueError("'low','medium','high' 중에 선택해 주세요.")
    if normalized_detail not in allowed_details :
        raise ValueError("'auto','low','high','original' 중에 선택해 주세요.")
    
    return normalized_effort,normalized_detail 

#-------------------------------------------------------------------------------
# api응답 추론 토큰 사용량 체크
def extract_reasoning_token(response:object) -> int:
    usage = getattr(response,'usage',None)                          #api 전체 사용량
    output_details = getattr(usage,'output_tokens_details',None)    #출력토큰 정보
    return getattr(output_details,'reasoning_tokens',0) or 0        #추론에 사용된 토큰정보

#-------------------------------------------------------------------------------
# open ai 이미지 분석 전달

def analyze_image(image_source:str,effort:str,detail:str) -> tuple[str,float,int] :
    effort,detail = validate_options(effort,detail) # 입력정보체크
    started_at = time.perf_counter()                # 시작시간

    #모델정보전달 - open ai전달
    response = client.responses.create(
        model = model,
        reasoning={'effort':effort}, #추론수준 - 정밀하게 추론할지
        instructions = system_instructions,
        input = [
            {
                'role':'user',
                'content':[
                    {'type':'input_text','text':analysis_prompt},
                    {
                        'type':'input_image',
                        'image_url':image_source,
                        'detail':detail,    #이미지 분석 난이도
                    },
                ],
            }
        ],
        # 실습이미지에 대한 응답을 서버측 대화상태로 보관하지 않음.
        store = False
        )
    #종료시간 - 시작시간
    elapsed = time.perf_counter() - started_at

    #정상종료가 되지 않았으면 에러처리
    if response.status != 'completed':
        details = getattr(response,'incomplete_details',None)
        reason = getattr(details,'reason','모름')
        raise RuntimeError(f'응답이 완료되지 않았습니다. :{reason}')
    #정상적인 결과
    result_text = response.output_text.strip()

    # 추론에 사용된 토큰 수 
    reasoning_tokens = extract_reasoning_token(response)
    return result_text,elapsed,reasoning_tokens #추론결과 , 경과시간, 토큰수

#----------------------------------------------------------------------------
# 입력정보 : url 체크

def validate_web_url(image_url:str) -> str:
    cleaned_url = image_url.strip() # 공백제거
    if any(charactor.isspace() for charactor in cleaned_url): #공백확인
        raise ValueError('URL에는 공백을 포함할 수 없습니다.')

    parsed = urlparse(cleaned_url) #urlparse : url 파싱하는 함수

    if parsed.scheme not in {'http','https'} or not parsed.netloc:
        raise ValueError('http,https로 시작하는 URL주소를 입력하세요.')

    return cleaned_url

#----------------------------------------------------------------------------
# 입력정보 : 로컬이미지 경로 체크

def resolve_local_path(raw_path:str) -> Path :
    cleaned_path = raw_path.strip().strip("")

    candidate = Path(cleaned_path).expanduser() # expanduser - 실제경로로 변환
    if not candidate.is_absolute(): #is_absolute - 절대경로인지 확인
        candidate = LAB_DIR / candidate
    return candidate.resolve() # 절대경로로 변환해서 return
#-----------------------------------------------------------------
# 이미지 파일 형식 체크

def detect_image_mime(image_bytes):
    # 파일 확장자가 제대로 되어 있는지 확인 jpg,png,webp 3가지
    # endwith('.jpg') -> .png
    if image_bytes.startswith(b"\xff\xd8\xff") : # jpg - byte 코드시작
        return 'image/jpg'
    if image_bytes.startswith(b"\x89PNG\r\n\x1a\n") : # png
        return 'image/png'
    if(
        len(image_bytes)>12 
        and image_bytes.startswith(b"RIFF") 
        and image_bytes[8:12] == b"WEBP"
    ):
        return 'image/webp'
    raise ValueError('파일 형식이 jpg,png,webp가 아닙니다. 형식을 확인 후 다시 업로드 해주세요.')

#-----------------------------------------------------------------------------
# Base64 파일 변환 open ai로 전달할 data변환해야 함.

def to_data_url(image_path:Path) -> str:
    image_size = image_path.stat().st_size #파일용량확인
    if image_size == 0:
        raise ValueError('빈 이미지 입니다.')
    if image_size > max_image_bytes:        #10MB
        raise ValueError('최대 이미지 크기는 10MB를 넘을수 없습니다.')

    # 이미지 파일 바이너리 데이터 읽음
    image_byte = image_path.read_bytes()
    # 이미지 형식이 맞는지 확인 - jpg,png,webp
    mime_type = detect_image_mime(image_byte)
    # base64 인코딩
    encoded = base64.b64encode(image_byte).decode('ascii')
    # data:image/png;base64,asdfsadfsadfsafd......
    return f'data:{mime_type};base64,{encoded}'

#--------------------------------------------------------------------
# 프로그램 시작

def main() -> None:
    try :
        mode = input('입력방식을 선택하세요. (url/file):').strip().lower()
        effort = input('추론수준을 선택하세요. (low/medium/high, 기본 medium):').strip().lower()
        detail = input('세부수준을 선택하세요. (auto/low/high/original, 기본 high):').strip().lower()
        effort = effort or 'medium'
        detail = detail or 'high'
        #이미지 링크 입력 /  url 또는 file
        if mode == 'url':
            # http,https 인지 확인 , location 포함되어 있는지 확인
            image_source = validate_web_url(input('이미지 url입력 : '))
        elif mode == 'file':
            # 상대경로이면 절대경로로 변경, jpg,png,webp 인지 체크
            image_path = resolve_local_path(input('로컬 이미지 경로입력 : '))
            # base64 변경
            image_source = to_data_url(image_path)
        else:
            raise ValueError('입력방식은 url 또는 file 만 가능합니다.')
        # 모델 전달 - openai 데이터 전달 / 분석결과,경과시간,사용토큰수
        result,elapsed,reasoning_tokens = analyze_image(
            image_source = image_source,
            effort=effort,
            detail=detail,
        )
        #출력 부분
        print()
        print('[ 분석결과 ]')
        print(result)
        print('[ 추론수준 ]')
        print(effort)
        print('[ 이미지 세부수준 ]')
        print(detail)
        print('[ 소요시간 ]')
        print(f'{elapsed:.2f}초')
        print('[ 추론토큰 ]')
        print(reasoning_tokens)
        print()
        print('[ 포스터 생성 시작 ]')

        generate_poster(result)

        print('[ 포스터 생성 완료 ]')
        
    except Exception as e:
        print(f'에러코드 : {e}')

def generate_poster(analysis_result) -> Path :
    started_at = time.perf_counter()
    final_prompt =f'''
    {poster_prompt}
    [여행지 분석결과]
    {analysis_result}
    '''

    result = client.images.generate(
        model = image_model,
        prompt= final_prompt,
        size = '1024x1536',
        quality= 'medium',
        output_format='png',
    )

    image_item = result.data[0] if result.data else None

    image_base64 = getattr(image_item,'b64_json',None)
    image_bytes = decode_png(image_base64,(1024,1536))

    OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
    base_image_path.write_bytes(image_bytes)

    print(f'생성파일 : {base_image_path.resolve()}')


    return base_image_path

#현재파일에서 시작하면 처음으로 main()함수를 바로 시작해 줌.
#실행한 위치의 이름이 __main__이면 main() 실행함
if __name__ == '__main__':
    main()






# 이미지분석을 합니다 . 파일을 업로드 하세요.
# url/file
# url경로를 입력하세요
# file경로를 입력하세요
# 이미지 품질 난이도 선택하세요.
# 이미지 분석 난이도를 선택하세요.

# 이미지 업로드

# 분석결과
