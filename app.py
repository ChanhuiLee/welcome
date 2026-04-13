"""
아이디어 대시보드 - Streamlit 웹 앱
Google Sheets에 저장된 아이디어를 시각화하고 관리하는 대시보드
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta

from config import CATEGORIES, STATUS_OPTIONS
import sheets_manager as sm
import idea_generator as ig


# ──────────────────────────────────────────────
# 헬퍼: 아이디어 카드 렌더링 (전역 정의)
# ──────────────────────────────────────────────
def _render_idea_cards(df: pd.DataFrame):
    status_colors = {
        "아이디어": "#6C63FF",
        "진행중": "#FF6B6B",
        "완료": "#51CF66",
        "보류": "#adb5bd",
    }
    for _, row in df.iterrows():
        tags_html = "".join(
            f'<span class="tag">{t.strip()}</span>'
            for t in str(row.get("태그", "")).split(",") if t.strip()
        )
        status = row.get("상태", "아이디어")
        color = status_colors.get(status, "#6C63FF")
        imp = "⭐" * int(row.get("중요도", 3))
        created = row.get("생성일", "")
        if pd.notna(created) and created != "":
            created = str(created)[:10]

        st.markdown(f"""
        <div class="idea-card">
            <div style="display:flex; justify-content:space-between; align-items:flex-start;">
                <div>
                    <strong style="font-size:1.05rem;">{row.get('제목', '')}</strong>
                    &nbsp;<span class="status-badge" style="background:{color}22; color:{color};">{status}</span>
                </div>
                <div style="text-align:right; font-size:0.8rem; color:#888;">
                    {imp}<br>{created}
                </div>
            </div>
            <p style="margin:8px 0; color:#555; font-size:0.9rem;">{row.get('설명', '')}</p>
            <div>
                <span style="font-size:0.8rem; color:#888;">📂 {row.get('카테고리', '')} &nbsp; 🏷️ </span>
                {tags_html}
            </div>
        </div>
        """, unsafe_allow_html=True)


# ──────────────────────────────────────────────
# 페이지 기본 설정
# ──────────────────────────────────────────────
st.set_page_config(
    page_title="아이디어 대시보드",
    page_icon="💡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ──────────────────────────────────────────────
# CSS 스타일
# ──────────────────────────────────────────────
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 12px;
        padding: 20px;
        color: white;
        text-align: center;
        margin-bottom: 8px;
    }
    .metric-value { font-size: 2.5rem; font-weight: 700; }
    .metric-label { font-size: 0.9rem; opacity: 0.85; margin-top: 4px; }
    .idea-card {
        border: 1px solid #e0e0e0;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 12px;
        background: #fafafa;
    }
    .tag { background: #e8f4fd; color: #1976d2; border-radius: 12px;
           padding: 2px 10px; font-size: 0.78rem; margin: 2px; display: inline-block; }
    .status-badge {
        border-radius: 8px; padding: 2px 10px; font-size: 0.78rem;
        font-weight: 600; display: inline-block;
    }
</style>
""", unsafe_allow_html=True)


# ──────────────────────────────────────────────
# 세션 상태 초기화
# ──────────────────────────────────────────────
if "df" not in st.session_state:
    st.session_state.df = None
if "last_loaded" not in st.session_state:
    st.session_state.last_loaded = None


# ──────────────────────────────────────────────
# 데이터 로드 (캐시: 5분)
# ──────────────────────────────────────────────
def load_data(force: bool = False) -> pd.DataFrame:
    now = datetime.now()
    cache_valid = (
        st.session_state.last_loaded is not None
        and (now - st.session_state.last_loaded).seconds < 300
        and not force
    )
    if cache_valid and st.session_state.df is not None:
        return st.session_state.df

    with st.spinner("Google Sheets에서 데이터 로딩 중..."):
        try:
            df = sm.load_ideas()
            st.session_state.df = df
            st.session_state.last_loaded = now
            return df
        except Exception as e:
            st.error(f"데이터 로드 실패: {e}")
            return pd.DataFrame()


# ──────────────────────────────────────────────
# 사이드바 네비게이션
# ──────────────────────────────────────────────
with st.sidebar:
    st.title("💡 아이디어 허브")
    st.markdown("---")

    page = st.radio(
        "메뉴",
        ["📊 대시보드", "💡 AI 아이디어 생성", "📝 아이디어 관리", "➕ 직접 입력"],
        label_visibility="collapsed",
    )

    st.markdown("---")
    if st.button("🔄 데이터 새로고침", use_container_width=True):
        load_data(force=True)
        st.success("새로고침 완료!")

    # 연결 정보
    st.markdown("---")
    st.caption("💾 저장소: Google Sheets")
    st.caption("🤖 AI: Claude Opus 4.6")


# ──────────────────────────────────────────────
# 페이지: 대시보드
# ──────────────────────────────────────────────
if page == "📊 대시보드":
    st.title("📊 아이디어 대시보드")

    df = load_data()

    if df.empty:
        st.info("저장된 아이디어가 없습니다. AI 생성 또는 직접 입력을 시작해보세요!")
        st.stop()

    # ── KPI 메트릭 ──
    total = len(df)
    this_week = df[df["생성일"] >= pd.Timestamp(datetime.now() - timedelta(days=7))] if "생성일" in df.columns else pd.DataFrame()
    in_progress = len(df[df["상태"] == "진행중"]) if "상태" in df.columns else 0
    completed = len(df[df["상태"] == "완료"]) if "상태" in df.columns else 0
    ai_generated = len(df[df["출처"] == "AI생성"]) if "출처" in df.columns else 0

    c1, c2, c3, c4, c5 = st.columns(5)
    for col, val, label in [
        (c1, total, "전체 아이디어"),
        (c2, len(this_week), "이번 주 추가"),
        (c3, in_progress, "진행중"),
        (c4, completed, "완료"),
        (c5, ai_generated, "AI 생성"),
    ]:
        col.markdown(
            f'<div class="metric-card"><div class="metric-value">{val}</div>'
            f'<div class="metric-label">{label}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")

    # ── 차트 행 1 ──
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.subheader("카테고리별 아이디어 수")
        if "카테고리" in df.columns:
            cat_counts = df["카테고리"].value_counts().reset_index()
            cat_counts.columns = ["카테고리", "수"]
            fig = px.bar(
                cat_counts, x="카테고리", y="수",
                color="수", color_continuous_scale="Blues",
                title="",
            )
            fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig, use_container_width=True)

    with chart_col2:
        st.subheader("상태별 분포")
        if "상태" in df.columns:
            status_counts = df["상태"].value_counts()
            color_map = {"아이디어": "#6C63FF", "진행중": "#FF6B6B", "완료": "#51CF66", "보류": "#CCC"}
            fig = px.pie(
                values=status_counts.values,
                names=status_counts.index,
                color=status_counts.index,
                color_discrete_map=color_map,
                hole=0.45,
            )
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig, use_container_width=True)

    # ── 차트 행 2 ──
    chart_col3, chart_col4 = st.columns(2)

    with chart_col3:
        st.subheader("날짜별 아이디어 생성 추이")
        if "생성일" in df.columns and not df["생성일"].isna().all():
            daily = df.groupby(df["생성일"].dt.date).size().reset_index()
            daily.columns = ["날짜", "수"]
            fig = px.area(daily, x="날짜", y="수", line_shape="spline")
            fig.update_traces(fill="tozeroy", fillcolor="rgba(102, 126, 234, 0.2)")
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0))
            st.plotly_chart(fig, use_container_width=True)

    with chart_col4:
        st.subheader("중요도 분포")
        if "중요도" in df.columns:
            imp_counts = df["중요도"].value_counts().sort_index()
            labels = {1: "⭐ 낮음", 2: "⭐⭐", 3: "⭐⭐⭐ 보통", 4: "⭐⭐⭐⭐", 5: "⭐⭐⭐⭐⭐ 높음"}
            fig = go.Figure(go.Bar(
                x=[labels.get(i, str(i)) for i in imp_counts.index],
                y=imp_counts.values,
                marker_color=["#dee2e6", "#adb5bd", "#6C63FF", "#845EF7", "#5C41E0"],
            ))
            fig.update_layout(margin=dict(l=0, r=0, t=10, b=0), showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

    # ── 최근 아이디어 ──
    st.markdown("---")
    st.subheader("최근 추가된 아이디어")
    recent = df.sort_values("생성일", ascending=False).head(5) if "생성일" in df.columns else df.head(5)
    _render_idea_cards(recent)


# ──────────────────────────────────────────────
# 페이지: AI 아이디어 생성
# ──────────────────────────────────────────────
elif page == "💡 AI 아이디어 생성":
    st.title("💡 AI 아이디어 생성")
    st.caption("Claude AI가 주제를 분석하여 창의적인 아이디어를 생성합니다.")

    with st.form("generate_form"):
        col_a, col_b = st.columns([3, 1])
        with col_a:
            topic = st.text_input(
                "주제 / 키워드",
                placeholder="예: 1인 창업자를 위한 자동화 도구, 헬스케어 앱, 교육 콘텐츠...",
            )
        with col_b:
            count = st.number_input("생성 수", min_value=1, max_value=20, value=5)

        context = st.text_area(
            "추가 맥락 (선택)",
            placeholder="타겟 사용자, 기술 스택, 예산 범위 등 추가 정보를 입력하세요.",
            height=80,
        )

        submitted = st.form_submit_button("🚀 아이디어 생성", use_container_width=True, type="primary")

    if submitted:
        if not topic:
            st.warning("주제를 입력해주세요.")
        else:
            with st.spinner(f"'{topic}' 주제로 {count}개 아이디어 생성 중..."):
                try:
                    ideas = ig.generate_ideas(topic, count, context)
                except Exception as e:
                    st.error(f"AI 생성 실패: {e}")
                    ideas = []

            if not ideas:
                st.error("아이디어 생성에 실패했습니다. API 키를 확인해주세요.")
            else:
                st.success(f"{len(ideas)}개 아이디어 생성 완료!")
                st.session_state["pending_ideas"] = ideas

    # 생성된 아이디어 미리보기 및 저장
    if "pending_ideas" in st.session_state and st.session_state["pending_ideas"]:
        ideas = st.session_state["pending_ideas"]
        st.markdown("---")
        st.subheader(f"생성된 아이디어 ({len(ideas)}개)")

        selected = []
        for i, idea in enumerate(ideas):
            with st.expander(f"{'⭐' * idea.get('importance', 3)}  **{idea.get('title', '')}**", expanded=True):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.write(idea.get("description", ""))
                    tags_html = "".join(
                        f'<span class="tag">{t.strip()}</span>'
                        for t in idea.get("tags", "").split(",") if t.strip()
                    )
                    st.markdown(f"**카테고리:** {idea.get('category', '')} &nbsp; {tags_html}", unsafe_allow_html=True)
                with col2:
                    if st.checkbox("저장", key=f"sel_{i}", value=True):
                        selected.append(i)

        col_save, col_clear = st.columns(2)
        with col_save:
            if st.button("💾 선택 항목 Google Sheets에 저장", type="primary", use_container_width=True):
                to_save = [ideas[i] for i in selected]
                if to_save:
                    with st.spinner("저장 중..."):
                        try:
                            ids = sm.save_ideas_bulk(to_save)
                            st.success(f"{len(ids)}개 저장 완료! (ID: {', '.join(ids[:3])}{'...' if len(ids) > 3 else ''})")
                            del st.session_state["pending_ideas"]
                            load_data(force=True)
                        except Exception as e:
                            st.error(f"저장 실패: {e}")
                else:
                    st.warning("저장할 항목을 선택해주세요.")
        with col_clear:
            if st.button("🗑️ 결과 지우기", use_container_width=True):
                del st.session_state["pending_ideas"]
                st.rerun()


# ──────────────────────────────────────────────
# 페이지: 아이디어 관리
# ──────────────────────────────────────────────
elif page == "📝 아이디어 관리":
    st.title("📝 아이디어 관리")

    df = load_data()

    if df.empty:
        st.info("저장된 아이디어가 없습니다.")
        st.stop()

    # ── 필터 ──
    with st.expander("🔍 필터", expanded=True):
        f1, f2, f3, f4 = st.columns(4)
        with f1:
            search_q = st.text_input("검색", placeholder="제목, 설명, 태그...")
        with f2:
            sel_cat = st.multiselect("카테고리", ["전체"] + CATEGORIES, default=["전체"])
        with f3:
            sel_status = st.multiselect("상태", ["전체"] + STATUS_OPTIONS, default=["전체"])
        with f4:
            sel_imp = st.slider("최소 중요도", 1, 5, 1)

    filtered = df.copy()
    if search_q:
        mask = (
            filtered["제목"].str.contains(search_q, case=False, na=False)
            | filtered["설명"].str.contains(search_q, case=False, na=False)
            | filtered["태그"].str.contains(search_q, case=False, na=False)
        )
        filtered = filtered[mask]
    if "전체" not in sel_cat and sel_cat:
        filtered = filtered[filtered["카테고리"].isin(sel_cat)]
    if "전체" not in sel_status and sel_status:
        filtered = filtered[filtered["상태"].isin(sel_status)]
    if "중요도" in filtered.columns:
        filtered = filtered[filtered["중요도"] >= sel_imp]

    st.caption(f"총 {len(filtered)}개 아이디어")

    # ── 테이블 뷰 ──
    view_mode = st.radio("보기 방식", ["카드", "테이블"], horizontal=True)

    if view_mode == "테이블":
        display_cols = ["ID", "제목", "카테고리", "상태", "중요도", "출처", "생성일"]
        show_df = filtered[[c for c in display_cols if c in filtered.columns]].copy()
        if "생성일" in show_df.columns:
            show_df["생성일"] = show_df["생성일"].dt.strftime("%Y-%m-%d").fillna("")
        st.dataframe(show_df, use_container_width=True, hide_index=True)
    else:
        _render_idea_cards(filtered.head(30))

    # ── 아이디어 상세 편집 ──
    st.markdown("---")
    st.subheader("아이디어 편집")
    if not filtered.empty:
        idea_options = {f"[{row['ID']}] {row['제목']}": row['ID'] for _, row in filtered.iterrows()}
        selected_title = st.selectbox("수정할 아이디어 선택", list(idea_options.keys()))
        selected_id = idea_options[selected_title]
        idea = sm.get_idea_by_id(selected_id)

        if idea:
            with st.form("edit_form"):
                e1, e2 = st.columns(2)
                with e1:
                    new_status = st.selectbox("상태", STATUS_OPTIONS, index=STATUS_OPTIONS.index(idea.get("상태", "아이디어")))
                    new_importance = st.slider("중요도", 1, 5, int(idea.get("중요도", 3)))
                with e2:
                    new_category = st.selectbox("카테고리", CATEGORIES, index=CATEGORIES.index(idea.get("카테고리", "기타")) if idea.get("카테고리") in CATEGORIES else 0)
                    new_tags = st.text_input("태그", value=idea.get("태그", ""))
                new_memo = st.text_area("메모", value=idea.get("메모", ""), height=80)
                save_edit = st.form_submit_button("💾 저장", type="primary")

            if save_edit:
                with st.spinner("업데이트 중..."):
                    try:
                        sm.update_idea(selected_id, {
                            "상태": new_status,
                            "중요도": new_importance,
                            "카테고리": new_category,
                            "태그": new_tags,
                            "메모": new_memo,
                        })
                        st.success("업데이트 완료!")
                        load_data(force=True)
                    except Exception as e:
                        st.error(f"업데이트 실패: {e}")

            # ── 아이디어 AI 확장 ──
            if st.button("🤖 이 아이디어 AI로 확장하기"):
                with st.spinner("AI가 아이디어를 분석하는 중..."):
                    try:
                        expanded = ig.expand_idea(idea.get("제목", ""), idea.get("설명", ""))
                        st.markdown("### AI 분석 결과")
                        st.markdown(expanded)
                    except Exception as e:
                        st.error(f"AI 확장 실패: {e}")

            # ── 삭제 ──
            with st.expander("⚠️ 위험 구역"):
                if st.button("🗑️ 이 아이디어 삭제", type="secondary"):
                    if sm.delete_idea(selected_id):
                        st.success("삭제 완료!")
                        load_data(force=True)
                        st.rerun()


# ──────────────────────────────────────────────
# 페이지: 직접 입력
# ──────────────────────────────────────────────
elif page == "➕ 직접 입력":
    st.title("➕ 아이디어 직접 입력")

    with st.form("add_form", clear_on_submit=True):
        title = st.text_input("제목 *", placeholder="아이디어 제목을 입력하세요")
        description = st.text_area("설명 *", placeholder="아이디어에 대해 자세히 설명해주세요", height=120)

        col1, col2, col3 = st.columns(3)
        with col1:
            category = st.selectbox("카테고리", CATEGORIES)
        with col2:
            status = st.selectbox("상태", STATUS_OPTIONS)
        with col3:
            importance = st.slider("중요도", 1, 5, 3)

        tags = st.text_input("태그", placeholder="태그1, 태그2, 태그3 (쉼표로 구분)")
        memo = st.text_area("메모 (선택)", height=60)

        submitted = st.form_submit_button("💾 저장하기", type="primary", use_container_width=True)

    if submitted:
        if not title or not description:
            st.warning("제목과 설명은 필수 항목입니다.")
        else:
            with st.spinner("저장 중..."):
                try:
                    idea_id = sm.save_idea(
                        title=title,
                        description=description,
                        category=category,
                        tags=tags,
                        status=status,
                        source="수동입력",
                        importance=importance,
                        memo=memo,
                    )
                    st.success(f"저장 완료! (ID: {idea_id})")
                    load_data(force=True)
                except Exception as e:
                    st.error(f"저장 실패: {e}")
