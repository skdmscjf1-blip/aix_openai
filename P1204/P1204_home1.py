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
import subprocess  # 파이썬에서 외부 프로그램 실행
import tempfile    # 임시 폴더 생성 및 자동 삭제



LAB_DIR = Path(__file__).resolve().parent
BASE_DIR = LAB_DIR.parent
INPUT_PATH = LAB_DIR/'input'/'new1.m4a'
OUTPUT_DIR = LAB_DIR/'outputs'
BASELINE_PATH = OUTPUT_DIR/'base.txt'
SEGMENTS_PATH = OUTPUT_DIR/'t_segments.json'

MAX_AUDIO_BYTES = 24_000_000
AUDIO_CHANNELS = 1
SAMPLE_RATE = 16000
BITRATE = '64k'
CHUNK_SECONDS = 40 * 60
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

    metadata:dict[str,int|float] = {'size_bytes':size_bytes}
    if suffix == '.wav':
        try :
            with wave.open(str(INPUT_PATH),'rb') as wav_file:
                frame_rate = wav_file.getframerate()
                frame_count = wav_file.getnframes()
                channels = wav_file.getnchannels()
                sample_width = wav_file.getsampwidth()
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
        except Exception as e:
            print(f'에러코드 : {e}')
    return metadata
# 음성 파일 자동 압축 함수
def compress_audio(input_path:Path,temp_dir:Path) -> Path:
    # 24mb 이하이면 원본파일 그대로 반환
    if input_path.stat().st_size <= MAX_AUDIO_BYTES:
        return input_path
    # 압축된 파일 저장경로
    compressed_path = temp_dir/'compressed.mp3'
    # FFmpeg 실행명령어
    command = [
        'ffmpeg',
        '-y',
        '-i',str(input_path),
        '-vn',
        '-ac',str(AUDIO_CHANNELS),
        '-ar',str(SAMPLE_RATE),
        '-b:a',BITRATE,
        '-map_metadata','-1',
        str(compressed_path)
    ]
    # FFmpeg 실행
    subprocess.run(
        command,
        check=True,
        capture_output=True
    )
    print('음성 파일 압축 완료')
    print(f'원본 용량 : {input_path.stat().st_size/1_000_000:.2f}MB')
    print(f'압축 용량 : {compressed_path.stat().st_size/1_000_000:.2f}MB')

    return compressed_path
# 음성 파일 자동 분할 함수
def split_audio(audio_path:Path,temp_dir:Path) -> list[Path]:
    #압축 후 24mb 이하이면 분할하지 않음
    if audio_path.stat().st_size <= MAX_AUDIO_BYTES:
        return [audio_path]
    #분할 파일 저장 경로
    split_path = temp_dir/'part_%03d.mp3'

    command = [
        'ffmpeg',
        '-y',
        '-i',str(audio_path),
        '-c','copy',
        '-f','segment',
        '-segment_time',str(CHUNK_SECONDS),
        '-reset_timestamps','1',
        str(split_path)
    ]
    subprocess.run(
        command,
        check=True,
        capture_output=True
    )
    # 분할된 파일을 이름 순서대로 가져오기
    audio_files = sorted(temp_dir.glob('part_*.mp3'))

    if not audio_files:
        raise ValueError('분할된 파일이 없습니다.')

    #분할된 파일 용량 검증
    for audio_file in audio_files:
        if audio_file.stat().st_size > MAX_AUDIO_BYTES:
            raise ValueError('분할 파일 용량이 초과되었습니다.')

        print(f'{audio_file.name}) : {audio_file.stat().st_size/1_000_000:.2f}MB')
    return audio_files

# 음성 파일 재생 시간 확인 함수
def get_audio_duration(audio_path:Path) -> float:

    command = [
        'ffprobe',
        '-v','error',
        '-show_entries','format=duration',
        '-of','default=noprint_wrappers=1:nokey=1',
        str(audio_path)
    ]

    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        check=True
    )
    return float(result.stdout.strip())

def transcribe_baseline() -> str:
    metadata = validate_audio_file()
    client = create_client()
    started_at = time.perf_counter()
    # 신규 : 전체 음성 텍스트 저장 리스트
    transcript_parts:list[str] = []
    # 기존 : 구간별 음성 정보 저장 리스트
    segment_rows: list[dict[str, float | str]] = []
    # 신규 : 분할된 음성의 시간 보정변수
    offset_seconds = 0.0
    # 신규 : 임시 폴더 생성
    with tempfile.TemporaryDirectory() as temp:
        temp_dir = Path(temp)
        # 1. 음성파일 압축
        compressd_path = compress_audio(INPUT_PATH,temp_dir)
        # 2. 음성파일 분할
        audio_files = split_audio(compressd_path,temp_dir)
        # 3. 분할된 파일을 하나씩 분석
        for index,audio_path in enumerate(audio_files,start=1):
            print(f'분석 진행 : {index}/{len(audio_files)}')
            #api 전송 전 파일 용량 최종 확인
            if audio_path.stat().st_size > MAX_AUDIO_BYTES:
                raise ValueError('api 전송 용량을 초과했습니다.')

            with audio_path.open('rb') as audio_file:
                transcription = client.audio.transcriptions.create(
                    model='whisper-1',
                    file = audio_file,
                    language='ko',
                    response_format='verbose_json',
                    timestamp_granularities=['segment'],
                )
        transcript_text = (getattr(transcription,'text','')or '').strip()

        # 분석된 텍스트를 리스트에 추가
        if transcript_text:
            transcript_parts.append(transcript_text)
        # 기존 구간별 음성 분석 코드
        if not transcript_text:
            raise ValueError('기본 전사(음성파일txt변환) 텍스트가 없습니다.')
#-------------------------------------------------------------------------------------------------------
        # 오류 문장의 원음 위치를 찾을 수 있도록 유효한 구간만 저장합니다.
        
        for segment in (getattr(transcription, "segments", None) or []):
            start = getattr(segment, "start", None)
            end = getattr(segment, "end", None)
            text = (getattr(segment, "text", "") or "").strip()

            # 검증하는 단계
            if not isinstance(start, (int, float)) or not isinstance(end, (int, float)):
                continue
            if start < 0 or end < start or not text:
                continue
            #신규 : 원복 녹음 시간으로 보정
            segment_rows.append(
                {
                    "start": round(float(start)+offset_seconds, 3),
                    "end": round(float(end)+offset_seconds, 3),
                    "text": text,
                }
            )
            # 다음 파일의 시작 시간 계산
            if index < len(audio_files):
                offset_seconds += get_audio_duration(audio_path)
            print(f'{index}번째 파일 분석 완료')

    transcript_text = '\n'.join(transcript_parts)
    if not transcript_text:
        raise ValueError('음성 변환 텍스트가 없습니다.')

    



        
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


