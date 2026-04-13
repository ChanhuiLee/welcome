"""
Claude AI 아이디어 생성 모듈
Anthropic Claude API를 사용하여 주제 기반 아이디어를 자동 생성
"""

import json
import re
from typing import Optional

import anthropic

from config import ANTHROPIC_API_KEY, IDEA_GENERATION_PROMPT

_client: Optional[anthropic.Anthropic] = None


def _get_client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
    return _client


def generate_ideas(
    topic: str,
    count: int = 5,
    context: str = "",
) -> list[dict]:
    """
    Claude API로 아이디어 생성

    Args:
        topic: 아이디어 주제/키워드
        count: 생성할 아이디어 수 (1~20)
        context: 추가 맥락 정보

    Returns:
        아이디어 딕셔너리 리스트
        [{"title": ..., "description": ..., "category": ..., "tags": ..., "importance": ...}]
    """
    count = max(1, min(count, 20))
    prompt = IDEA_GENERATION_PROMPT.format(
        topic=topic,
        count=count,
        context=context if context else "없음",
    )

    client = _get_client()
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=4096,
        system="당신은 창의적이고 실용적인 아이디어를 생성하는 전문가입니다. 항상 유효한 JSON 형식으로만 응답하세요.",
        messages=[{"role": "user", "content": prompt}],
    )

    raw = message.content[0].text.strip()
    ideas = _parse_ideas(raw)

    # 출처 표시 추가
    for idea in ideas:
        idea["source"] = "AI생성"
        idea["status"] = "아이디어"

    return ideas


def _parse_ideas(raw: str) -> list[dict]:
    """Claude 응답에서 JSON 파싱. 마크다운 코드블록도 처리"""
    # ```json ... ``` 블록 제거
    cleaned = re.sub(r"```(?:json)?", "", raw).replace("```", "").strip()

    try:
        data = json.loads(cleaned)
        if isinstance(data, dict) and "ideas" in data:
            return data["ideas"]
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        # JSON 블록만 추출 시도
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            try:
                data = json.loads(match.group())
                if "ideas" in data:
                    return data["ideas"]
            except json.JSONDecodeError:
                pass

    return []


def expand_idea(idea_title: str, idea_description: str) -> str:
    """기존 아이디어를 확장하여 상세 분석 생성"""
    client = _get_client()
    message = client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2048,
        system="당신은 아이디어를 구체화하고 실행 계획을 세우는 전문가입니다.",
        messages=[{
            "role": "user",
            "content": f"""다음 아이디어를 더 구체적으로 발전시켜 주세요.

아이디어 제목: {idea_title}
현재 설명: {idea_description}

다음 항목을 포함하여 분석해주세요:
1. 핵심 가치 제안
2. 타겟 사용자
3. 구현 방법 (단계별)
4. 예상 리소스/비용
5. 잠재적 위험 및 해결 방안
6. 성공 지표""",
        }],
    )

    return message.content[0].text
