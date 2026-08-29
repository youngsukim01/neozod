import os

import anthropic
import pandas as pd
import plotly.express as px
import streamlit as st

CHAT_MODEL = "claude-sonnet-5"


def get_api_key():
    try:
        return st.secrets["ANTHROPIC_API_KEY"]
    except Exception:
        return os.environ.get("ANTHROPIC_API_KEY")

st.set_page_config(page_title="삼성 vs LG 전자제품 대시보드", layout="wide")

DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "삼성_LG_전자제품_샘플.csv")


@st.cache_data
def load_data(path, mtime):
    df = pd.read_csv(path)
    df["수집일"] = pd.to_datetime(df["수집일"])
    df["출시일"] = pd.to_datetime(df["출시일"])
    df["순긍정도"] = df["소비자긍정도"] - df["소비자부정도"]
    return df


df = load_data(DATA_PATH, os.path.getmtime(DATA_PATH))

st.title("📊 삼성 vs LG 전자제품 소비자 반응 대시보드")
st.caption("이커머스 플랫폼에서 수집한 삼성/LG 전자제품 가격 및 소비자 반응 데이터를 비교 분석합니다.")

# ── 사이드바 필터 ─────────────────────────────────────
st.sidebar.header("필터")

manufacturers = sorted(df["제조사"].unique())
sel_manufacturers = st.sidebar.multiselect("제조사", manufacturers, default=manufacturers)

categories = sorted(df["분류"].unique())
sel_categories = st.sidebar.multiselect("분류", categories, default=categories)

platforms = sorted(df["수집플랫폼"].unique())
sel_platforms = st.sidebar.multiselect("수집플랫폼", platforms, default=platforms)

min_date, max_date = df["수집일"].min().date(), df["수집일"].max().date()
sel_date_range = st.sidebar.date_input(
    "수집일 범위", value=(min_date, max_date), min_value=min_date, max_value=max_date
)

min_price, max_price = int(df["가격"].min()), int(df["가격"].max())
sel_price_range = st.sidebar.slider(
    "가격 범위(원)", min_value=min_price, max_value=max_price,
    value=(min_price, max_price), step=10000, format="%d",
)

if len(sel_date_range) == 2:
    start_date, end_date = sel_date_range
else:
    start_date, end_date = min_date, max_date

filtered = df[
    df["제조사"].isin(sel_manufacturers)
    & df["분류"].isin(sel_categories)
    & df["수집플랫폼"].isin(sel_platforms)
    & (df["수집일"].dt.date >= start_date)
    & (df["수집일"].dt.date <= end_date)
    & (df["가격"] >= sel_price_range[0])
    & (df["가격"] <= sel_price_range[1])
]

if filtered.empty:
    st.warning("선택한 조건에 해당하는 데이터가 없습니다. 필터를 조정해주세요.")
    st.stop()

# ── KPI 카드 ─────────────────────────────────────
st.subheader("핵심 지표")
k1, k2, k3, k4 = st.columns(4)
k1.metric("전체 상품 수", f"{len(filtered):,}개")
k2.metric("평균 가격", f"{filtered['가격'].mean():,.0f}원")
k3.metric("평균 소비자반응지표", f"{filtered['소비자반응지표'].mean():.1f}")
k4.metric("평균 순긍정도(긍정-부정)", f"{filtered['순긍정도'].mean():.1f}")

st.markdown("##### 제조사별 비교")
mfr_col1, mfr_col2 = st.columns(2)
mfr_cols = {"삼성": mfr_col1, "LG": mfr_col2}
for mfr, col in mfr_cols.items():
    sub = filtered[filtered["제조사"] == mfr]
    with col:
        st.markdown(f"**{mfr}**")
        if sub.empty:
            st.info("데이터 없음")
        else:
            a, b = st.columns(2)
            a.metric("상품 수", f"{len(sub):,}개")
            b.metric("평균 가격", f"{sub['가격'].mean():,.0f}원")
            c, d = st.columns(2)
            c.metric("평균 반응지표", f"{sub['소비자반응지표'].mean():.1f}")
            d.metric("평균 순긍정도", f"{sub['순긍정도'].mean():.1f}")

st.divider()

# ── 제조사 비교 섹션 ─────────────────────────────────────
st.subheader("제조사 비교")
c1, c2 = st.columns(2)

with c1:
    st.markdown("**분류별 평균 소비자반응지표**")
    cat_mfr = (
        filtered.groupby(["분류", "제조사"])["소비자반응지표"].mean().reset_index()
    )
    fig = px.bar(
        cat_mfr, x="분류", y="소비자반응지표", color="제조사", barmode="group",
    )
    st.plotly_chart(fig, use_container_width=True)

with c2:
    st.markdown("**제조사별 가격 분포**")
    fig = px.box(filtered, x="제조사", y="가격", color="제조사", points="all")
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── 추이 섹션 ─────────────────────────────────────
st.subheader("소비자반응지표 추이")
trend = (
    filtered.groupby([pd.Grouper(key="수집일", freq="D"), "제조사"])["소비자반응지표"]
    .mean()
    .reset_index()
)
fig = px.line(trend, x="수집일", y="소비자반응지표", color="제조사", markers=True)
st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── 긍정/부정 분석 섹션 ─────────────────────────────────────
st.subheader("긍정·부정 반응 분석")
c3, c4 = st.columns(2)

with c3:
    st.markdown("**긍정도 vs 부정도** (버블 크기=가격)")
    fig = px.scatter(
        filtered, x="소비자긍정도", y="소비자부정도", color="제조사",
        size="가격", hover_name="상품명", hover_data=["분류", "수집플랫폼"],
    )
    st.plotly_chart(fig, use_container_width=True)

with c4:
    st.markdown("**플랫폼별 평균 소비자반응지표**")
    plat = filtered.groupby("수집플랫폼")["소비자반응지표"].mean().reset_index()
    fig = px.bar(plat.sort_values("소비자반응지표", ascending=False), x="수집플랫폼", y="소비자반응지표")
    st.plotly_chart(fig, use_container_width=True)

st.divider()

# ── 랭킹 & 상세 테이블 ─────────────────────────────────────
st.subheader("랭킹")
r1, r2 = st.columns(2)
with r1:
    st.markdown("**소비자반응지표 상위 5개**")
    top5 = filtered.nlargest(5, "소비자반응지표")[["상품명", "제조사", "소비자반응지표", "가격"]]
    st.dataframe(top5, hide_index=True, use_container_width=True)
with r2:
    st.markdown("**소비자반응지표 하위 5개**")
    bottom5 = filtered.nsmallest(5, "소비자반응지표")[["상품명", "제조사", "소비자반응지표", "가격"]]
    st.dataframe(bottom5, hide_index=True, use_container_width=True)

st.subheader("상세 데이터")
display_df = filtered.sort_values("수집일", ascending=False).copy()
display_df["수집일"] = display_df["수집일"].dt.strftime("%Y-%m-%d")
display_df["출시일"] = display_df["출시일"].dt.strftime("%Y-%m-%d")
st.dataframe(display_df, hide_index=True, use_container_width=True)

st.divider()

# ── AI 데이터 분석 챗봇 ─────────────────────────────────────
st.subheader("💬 데이터 분석 챗봇")
st.caption("현재 필터가 적용된 데이터를 기준으로 질문에 답합니다.")

api_key = get_api_key()

if "chat_messages" not in st.session_state:
    st.session_state.chat_messages = []

if not api_key:
    st.info("챗봇을 사용하려면 환경변수 `ANTHROPIC_API_KEY`를 설정하거나 `.streamlit/secrets.toml`에 추가하세요.")
else:
    if st.button("대화 초기화"):
        st.session_state.chat_messages = []

    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    if question := st.chat_input("예: 삼성과 LG 중 어느 쪽 반응이 더 좋아?"):
        st.session_state.chat_messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)

        system_prompt = (
            "당신은 삼성/LG 전자제품 소비자 반응 데이터를 분석하는 도우미입니다. "
            "아래는 현재 대시보드 필터가 적용된 데이터(CSV 형식)입니다. "
            "이 데이터만 근거로 간결하고 정확하게 한국어로 답변하세요. "
            "데이터에 없는 내용은 추측하지 말고 없다고 답하세요.\n\n"
            f"{filtered.to_csv(index=False)}"
        )

        with st.chat_message("assistant"):
            with st.spinner("분석 중..."):
                try:
                    client = anthropic.Anthropic(api_key=api_key)
                    response = client.messages.create(
                        model=CHAT_MODEL,
                        max_tokens=1024,
                        system=system_prompt,
                        messages=[{"role": "user", "content": question}],
                    )
                    answer = response.content[0].text
                except Exception as e:
                    answer = f"오류가 발생했습니다: {e}"
                st.markdown(answer)

        st.session_state.chat_messages.append({"role": "assistant", "content": answer})
