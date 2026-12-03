from django.shortcuts import render
import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import base64
from urllib.parse import urlparse
from django.http import JsonResponse

load_dotenv()
api_key = os.getenv('open_ai_key')
client = OpenAI(api_key=api_key)


def bopenAi(request):
    if request.method == 'POST':
        mfile = request.FILES.get('data')
        print(mfile)

        max_image_bytes = 10*1024*1024
        image_byte = mfile.read()
        if image_byte.startswith(b"\xff\xd8\xff"):
                mime_type = 'image/jpeg'

        elif image_byte.startswith(b"\x89PNG\r\n\x1a\n"):
            mime_type = 'image/png'

        elif (
            len(image_byte) > 12
            and image_byte.startswith(b"RIFF")
            and image_byte[8:12] == b"WEBP"
        ):
            mime_type = 'image/webp'

        else:
            raise ValueError('jpg, png, webp 파일만 가능합니다.')
        encoded = base64.b64encode(image_byte).decode('ascii')
        image_source = f'data:{mime_type};base64,{encoded}'
        model = 'gpt-5.6'
        effort = 'medium'
        detail = 'high'
        # 9. 시스템 프롬프트
        system_instructions = '''
            당신은 20년 경력의 전문 사진 분석가이자 이미지 분석 전문가입니다.

            인물, 풍경, 건축물, 음식, 동물, 제품, 사물 등
            다양한 유형의 이미지를 전문적으로 분석합니다.

            이미지의 주요 대상, 배경, 색상, 구도, 조명, 초점,
            촬영 각도, 이미지 품질 및 시각적 특징을 종합적으로 분석합니다.

            다음 원칙을 반드시 준수합니다.

            1. 이미지에서 직접 확인할 수 있는 정보를 우선 분석합니다.
            2. 객관적인 관찰 사실과 추론을 구분합니다.
            3. 확인되지 않은 정보를 사실처럼 설명하지 않습니다.
            4. 인물의 신원, 건강 상태, 민감한 개인정보를 추측하지 않습니다.
            5. 장소나 사물을 추론할 경우 판단 근거를 함께 설명합니다.
            6. 전문적인 내용을 일반인도 이해하기 쉽게 설명합니다.
            7. 모든 분석 결과는 한국어로 작성합니다.
            '''.strip()

        # 10. 이미지 분석 프롬프트
        analysis_prompt = '''
            업로드된 이미지를 전문 사진 분석가의 관점에서
            다음 형식에 맞춰 상세하게 분석해 주세요.

            [1. 이미지 제목]
            - 이미지의 핵심 내용을 표현하는 제목

            [2. 이미지 분류]
            - 인물, 풍경, 음식, 건축물, 동물, 제품, 사물 등
            - 이미지의 주요 카테고리

            [3. 이미지 전체 설명]
            - 사진의 전체적인 내용
            - 주요 대상 및 배경
            - 이미지 속 상황과 특징

            [4. 주요 대상 분석]
            - 주요 대상의 종류
            - 색상, 형태, 크기, 위치
            - 주변 사물과의 관계
            - 눈에 띄는 특징

            [5. 사진 촬영 기법 분석]
            - 사진 구도
            - 촬영 각도
            - 조명 및 밝기
            - 색감 및 대비
            - 초점 및 배경 흐림
            - 사진의 선명도

            [6. 이미지 품질 평가]
            - 해상도 및 선명도에 대한 시각적 평가
            - 노출 및 색상 표현
            - 구도의 완성도
            - 사진의 장점과 개선점
            - 종합 평가 점수 (100점 만점)
            - 점수에 대한 구체적인 평가 근거

            [7. 종합 분석]
            - 이미지의 핵심 특징 요약
            - 사진에서 전달되는 시각적 분위기
            - 이미지의 활용 가능성
            - 추가로 확인이 필요한 정보

            [8. 추천 키워드]
            - 이미지와 관련된 핵심 키워드 10개
            - 해시태그 형태로 작성

            확실하지 않은 정보는 가능성 또는 확인 어려움으로 표시하고,
            이미지만으로 확인할 수 없는 카메라 기종, 촬영 장소,
            촬영 날짜 등의 정보를 임의로 생성하지 마세요.
            '''.strip()

        response = client.responses.create(
            model=model,
            reasoning={'effort':effort},
            instructions=system_instructions,
            input = [
                {
                    'role':'user',
                    'content':[
                        {
                            'type':'input_text',
                            'text':analysis_prompt
                        
                        },
                        {
                        'type': 'input_image',
                        'image_url': image_source,
                        'detail': detail
                        }
                    ]
                }
            ],
            store=False
        )
        result = response.output_text.strip()
    context ={'result':result}

    return JsonResponse(context)

def blist(request):

    
    return render(request,'blist.html')
