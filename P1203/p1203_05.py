#  음성파일을 올리면 음성 text문자로 변환 저장
# 기획자: 현재 서비스 기획안과 주요 기능 정의를 완료했습니다. 사용자 요구사항을 반영하여 화면 설계를 진행하고 있습니다.
# 개발자: 기본적인 시스템 개발은 약 70% 완료되었습니다. 현재 OpenAI API 연동과 데이터 처리 기능을 구현하고 있으며,
# 일부 오류 수정이 필요한 상황입니다.
# 비밀문서 담당은 기획실 홍길동이 담당하고 있고, 전화번호는 010-1234-5678 입니다.


import os
import time
from pathlib import Path
from dotenv import load_dotenv
import openai
from openai import OpenAI
import wave
import json



LAB_DIR = Path(__file__).resolve().parent
BASE_DIR = LAB_DIR.parent
INPUT_PATH = LAB_DIR/'input'/'new.wav'
OUTPUT_DIR = LAB_DIR/'outputs'
BASELINE_PATH = OUTPUT_DIR/'base2.txt'
SEGMENTS_PATH = OUTPUT_DIR/'t_segments.json'

MAX_AUDIO_BYTES = 25_000_000
SUPPORTED_SUFFIXES = {'.mp3','.mp4','.mpeg','.mpga','.m4a','.wav','.webm'}

def create_client() -> OpenAI :
    load_dotenv(BASE_DIR/'.env')
    api_key = os.getenv('open_ai_key')
    return OpenAI(api_key=api_key)

def validate_audio_file() -> dict[str,int|float]:
    if not INPUT_PATH.is_file() :
        raise FileNotFoundError('파일이 존재하지 않습니다.')
    suffix = INPUT_PATH.suffix.lower()

    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError('지원되는 확장자 파일이 아닙니다.')

    size_bytes = INPUT_PATH.stat().st_size

    if size_bytes > MAX_AUDIO_BYTES:
        raise ValueError('오디오 파일용량이 25mb 이하여야 합니다.')

    metadata:dict[str,int|float] = {'size_bytes':size_bytes}
    if suffix == '.wav':
        try :
            with wave.open(str(INPUT_PATH),'rb') as wav_file:
                frame_rate = wav_file.getframerate()
                frame_count = wav_file.getnframes()
                channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
        except Exception as e:
            print(f'에러코드 : {e}')
    if frame_rate <=0 or frame_count <=0 or channels<=0 or sample_width<=0 :
        raise ValueError('wav 파일 정보가 올바르지 않습니다.')
    metadata.update(
        {
        'duration_seconds':frame_count/frame_rate,
        'frame_rate':frame_rate,
        'channels':channels,
        'sample_width':sample_width
        }
    )
    return metadata

def transcribe_baseline() -> str:
    metadata = validate_audio_file()
    client = create_client()
    started_at = time.perf_counter()
    with INPUT_PATH.open('rb') as audio_file:
        transcription = client.audio.transcriptions.create(
            model = 'whisper-1',
            file = audio_file,
            language='ko',
            response_format='verbose_json',
            timestamp_granularities=['segment'], #음성을 구간별 분리
        )
        transcript_text = (getattr(transcription,'text','')or '').strip()
        if not transcript_text:
            raise ValueError('기본 전사(음성파일txt변환) 텍스트가 없습니다.')
#-------------------------------------------------------------------------------------------------------
        # 오류 문장의 원음 위치를 찾을 수 있도록 유효한 구간만 저장합니다.
        segment_rows: list[dict[str, float | str]] = []
        for segment in (getattr(transcription, "segments", None) or []):
            start = getattr(segment, "start", None)
            end = getattr(segment, "end", None)
            text = (getattr(segment, "text", "") or "").strip()

            # 검증하는 단계
            if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
                continue
            if start < 0 or end < start or not text:
                continue

            # 리스트타입 - dict형태
            segment_rows.append(
                {
                    "start": round(float(start), 3),
                    "end": round(float(end), 3),
                    "text": text,
                }
            )


        
#-------------------------------------------------------------------------------------------------------
        OUTPUT_DIR.mkdir(parents=True,exist_ok=True)
        BASELINE_PATH.write_text(transcript_text,encoding='utf-8')

        SEGMENTS_PATH.write_text(
            #json 타입으로 변경 / ensure_ascii: ascii문자 그대로 저장 / indent : 줄바꿈 2줄
            json.dumps(segment_rows, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )



        finished_at = time.perf_counter() - started_at

        print(f"파일크기 : {metadata['size_bytes']}")
        if 'duration_seconds' in metadata:    
            print(f"녹음길이 : {metadata['duration_seconds']}")
        print(f"기본전사글자 : {transcript_text}")
        print(f"저장파일 : {BASELINE_PATH.resolve()}")
        print(f"소요시간 : {finished_at:.2f}")

        return transcript_text

if __name__ =='__main__':
    try:
        transcribe_baseline()
    except Exception as e:
        print(f'에러코드 : {e}')


