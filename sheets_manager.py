"""
Google Sheets CRUD 관리자
아이디어 데이터를 Google Sheets에 저장하고 읽어오는 모듈
"""

import uuid
from datetime import datetime
from typing import Optional

import gspread
import pandas as pd
from google.oauth2.service_account import Credentials

from config import (
    GOOGLE_SERVICE_ACCOUNT_FILE,
    SPREADSHEET_ID,
    IDEAS_SHEET_NAME,
    SHEET_HEADERS,
)

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_client() -> gspread.Client:
    creds = Credentials.from_service_account_file(GOOGLE_SERVICE_ACCOUNT_FILE, scopes=SCOPES)
    return gspread.authorize(creds)


def get_or_create_sheet() -> gspread.Worksheet:
    """스프레드시트에서 아이디어 시트를 가져오거나 없으면 새로 생성"""
    client = get_client()
    spreadsheet = client.open_by_key(SPREADSHEET_ID)

    try:
        sheet = spreadsheet.worksheet(IDEAS_SHEET_NAME)
    except gspread.WorksheetNotFound:
        sheet = spreadsheet.add_worksheet(title=IDEAS_SHEET_NAME, rows=1000, cols=len(SHEET_HEADERS))
        sheet.append_row(SHEET_HEADERS)
        _apply_header_formatting(sheet)

    # 헤더가 없으면 추가
    existing = sheet.row_values(1)
    if not existing or existing[0] != "ID":
        sheet.insert_row(SHEET_HEADERS, 1)
        _apply_header_formatting(sheet)

    return sheet


def _apply_header_formatting(sheet: gspread.Worksheet):
    """헤더 행에 굵은 글씨 포맷 적용"""
    try:
        sheet.format("A1:K1", {
            "textFormat": {"bold": True},
            "backgroundColor": {"red": 0.2, "green": 0.4, "blue": 0.8},
        })
    except Exception:
        pass  # 포맷 실패는 무시


def load_ideas() -> pd.DataFrame:
    """Google Sheets에서 모든 아이디어 로드 → DataFrame 반환"""
    sheet = get_or_create_sheet()
    records = sheet.get_all_records(expected_headers=SHEET_HEADERS)

    if not records:
        return pd.DataFrame(columns=SHEET_HEADERS)

    df = pd.DataFrame(records)
    if "생성일" in df.columns:
        df["생성일"] = pd.to_datetime(df["생성일"], errors="coerce")
    if "수정일" in df.columns:
        df["수정일"] = pd.to_datetime(df["수정일"], errors="coerce")
    if "중요도" in df.columns:
        df["중요도"] = pd.to_numeric(df["중요도"], errors="coerce").fillna(3).astype(int)

    return df


def save_idea(
    title: str,
    description: str,
    category: str,
    tags: str,
    status: str = "아이디어",
    source: str = "수동입력",
    importance: int = 3,
    memo: str = "",
) -> str:
    """아이디어 1건을 Google Sheets에 저장하고 생성된 ID 반환"""
    sheet = get_or_create_sheet()
    idea_id = str(uuid.uuid4())[:8].upper()
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    row = [
        idea_id,
        title,
        description,
        category,
        tags,
        status,
        source,
        importance,
        now,
        now,
        memo,
    ]
    sheet.append_row(row, value_input_option="USER_ENTERED")
    return idea_id


def save_ideas_bulk(ideas: list[dict]) -> list[str]:
    """여러 아이디어를 한 번에 Google Sheets에 저장 (AI 생성용)"""
    sheet = get_or_create_sheet()
    ids = []
    rows = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for idea in ideas:
        idea_id = str(uuid.uuid4())[:8].upper()
        ids.append(idea_id)
        rows.append([
            idea_id,
            idea.get("title", ""),
            idea.get("description", ""),
            idea.get("category", "기타"),
            idea.get("tags", ""),
            idea.get("status", "아이디어"),
            idea.get("source", "AI생성"),
            idea.get("importance", 3),
            now,
            now,
            idea.get("memo", ""),
        ])

    if rows:
        sheet.append_rows(rows, value_input_option="USER_ENTERED")

    return ids


def update_idea(idea_id: str, updates: dict) -> bool:
    """ID로 아이디어를 찾아 지정된 필드 업데이트"""
    sheet = get_or_create_sheet()
    all_ids = sheet.col_values(1)  # ID 컬럼

    try:
        row_idx = all_ids.index(idea_id) + 1  # 1-indexed
    except ValueError:
        return False

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    updates["수정일"] = now

    for field, value in updates.items():
        if field in SHEET_HEADERS:
            col_idx = SHEET_HEADERS.index(field) + 1
            sheet.update_cell(row_idx, col_idx, value)

    return True


def delete_idea(idea_id: str) -> bool:
    """ID로 아이디어 행 삭제"""
    sheet = get_or_create_sheet()
    all_ids = sheet.col_values(1)

    try:
        row_idx = all_ids.index(idea_id) + 1
    except ValueError:
        return False

    sheet.delete_rows(row_idx)
    return True


def get_idea_by_id(idea_id: str) -> Optional[dict]:
    """ID로 단일 아이디어 조회"""
    df = load_ideas()
    row = df[df["ID"] == idea_id]
    if row.empty:
        return None
    return row.iloc[0].to_dict()
