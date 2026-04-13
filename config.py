import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_SERVICE_ACCOUNT_FILE = os.getenv("GOOGLE_SERVICE_ACCOUNT_FILE", "service_account.json")
SPREADSHEET_ID = os.getenv("SPREADSHEET_ID", "")
IDEAS_SHEET_NAME = os.getenv("IDEAS_SHEET_NAME", "Ideas")

# Google Sheets 컬럼 구조
SHEET_HEADERS = [
    "ID",
    "제목",
    "설명",
    "카테고리",
    "태그",
    "상태",          # 아이디어/진행중/완료/보류
    "출처",          # AI생성/수동입력
    "중요도",        # 1~5
    "생성일",
    "수정일",
    "메모",
]

CATEGORIES = [
    "제품/서비스",
    "기술",
    "마케팅",
    "비즈니스 모델",
    "콘텐츠",
    "개선사항",
    "연구/학습",
    "기타",
]

STATUS_OPTIONS = ["아이디어", "진행중", "완료", "보류"]

IDEA_GENERATION_PROMPT = """당신은 창의적인 아이디어 생성 전문가입니다.
주어진 주제나 키워드를 바탕으로 실용적이고 혁신적인 아이디어를 생성해주세요.

각 아이디어는 다음 JSON 형식으로 반환해주세요:
{{
  "ideas": [
    {{
      "title": "아이디어 제목 (간결하게)",
      "description": "아이디어 상세 설명 (2-3문장)",
      "category": "카테고리 (제품/서비스, 기술, 마케팅, 비즈니스 모델, 콘텐츠, 개선사항, 연구/학습, 기타 중 하나)",
      "tags": "태그1, 태그2, 태그3",
      "importance": 점수(1~5 정수)
    }}
  ]
}}

주제: {topic}
수량: {count}개
추가 맥락: {context}
"""
