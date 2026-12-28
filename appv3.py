import math
from datetime import date, datetime, time, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(page_title="카페인 5주 캘린더", page_icon="📅", layout="wide")

# 음료별 1개당 카페인 함량 (mg) - 실제 제품과 다를 수 있는 '예시 값'
BEVERAGE_DATA = {
    "아메리카노 (1잔)": 150,           # 예시 값
    "핫식스 / 에너지드링크 (1캔)": 60,  # 예시 값
    "몬스터 에너지 (1캔)": 100,        # 예시 값
    "스누피 커피우유 (1팩)": 237,      # 예시 값
    "콜라 (1캔)": 35,                 # 예시 값
    "녹차 (1잔)": 30,                 # 예시 값
}

# 약물동력학 상수 (문헌 참고치 / '예시 값' 포함)
CAFFEINE_MOLAR_MASS = 194.19   # 카페인 분자량 (g/mol = mg/mmol)
TARGET_UMOL_L = 7.3            # 수면 방해 기준 혈중 농도 (μmol/L)
VOLUME_OF_DISTRIBUTION = 0.6   # 분포 용적 Vd (L/kg) - 예시 값
HALF_LIFE_HOURS = 5.0          # 카페인 반감기 (시간) - 예시 값

if "logs_by_date" not in st.session_state:
    st.session_state.logs_by_date = {}
if "selected_date" not in st.session_state:
    st.session_state.selected_date = date.today()
if "next_log_id" not in st.session_state:
    st.session_state.next_log_id = 1

# 이번 주 월요일 ~ 4주 전 주 일요일 (총 5주 = 35일)
today = date.today()
this_week_monday = today - timedelta(days=today.weekday())
grid_start = this_week_monday - timedelta(weeks=4)
grid_dates = [grid_start + timedelta(days=i) for i in range(35)]

# 달력 칸 스타일 (선택 날짜 하이라이트 + 칸 안 기록 가독성)
st.markdown(
    """
    <style>
    .cal-cell {
        border: 1.5px solid #cbd5e1;
        border-radius: 10px;
        padding: 8px;
        min-height: 118px;
        background-color: #ffffff;
        margin-bottom: 6px;
        font-size: 0.82rem;
    }
    .cal-cell.selected {
        border: 2.5px solid #2563eb;
        background-color: #dbeafe;
    }
    .cal-cell.has-log:not(.selected) {
        background-color: #fef3c7;
        border-color: #f59e0b;
    }
    .cal-date {
        font-weight: 700;
        margin-bottom: 4px;
        color: #0f172a;
    }
    .cal-item {
        line-height: 1.25;
        margin-bottom: 2px;
        color: #1e293b;
        word-break: keep-all;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("📅 카페인 기록 달력 (이번 주 ~ 4주 전)")
st.caption("※ 음료 함량, 분포 용적(0.6 L/kg, 예시 값), 반감기(5.0시간, 예시 값)는 실제 측정치가 아닙니다.")

# 상단 설정 (몸무게 & 현재 시각)
s_col1, s_col2 = st.columns([1, 2])
with s_col1:
    weight = st.number_input("몸무게 (kg)", min_value=30.0, max_value=150.0, value=60.0, step=1.0)
with s_col2:
    now_time = st.time_input(
        "현재 시각 (잔여량 계산 기준)",
        value=datetime.now().time().replace(second=0, microsecond=0),
    )

selected_date: date = st.session_state.selected_date
weekdays = ["월", "화", "수", "목", "금", "토", "일"]

# ==========================================
# 1. 5주 큰 달력 그리드 (선택 하이라이트 + 칸 안 기록)
# ==========================================
head_cols = st.columns(7)
for idx, day_name in enumerate(weekdays):
    head_cols[idx].markdown(f"<div style='text-align:center;font-weight:700;'>{day_name}</div>", unsafe_allow_html=True)

for week_idx in range(5):
    row_cols = st.columns(7)
    for day_idx in range(7):
        d = grid_dates[week_idx * 7 + day_idx]
        key = d.isoformat()
        day_logs = sorted(st.session_state.logs_by_date.get(key, []), key=lambda x: x["drink_time"])

        classes = ["cal-cell"]
        if d == selected_date:
            classes.append("selected")
        if day_logs:
            classes.append("has-log")

        if day_logs:
            items_html = "".join(
                f"<div class='cal-item'>{x['drink_time'].strftime('%H:%M')} {x['drink'].split(' ')[0]} {x['mg']}mg</div>"
                for x in day_logs[:3]
            )
            if len(day_logs) > 3:
                items_html += f"<div class='cal-item'>+{len(day_logs) - 3}건 더</div>"
        else:
            items_html = "<div class='cal-item' style='color:#94a3b8;'>기록 없음</div>"

        cell_html = (
            f"<div class='{' '.join(classes)}'>"
            f"<div class='cal-date'>{d.month}/{d.day}</div>"
            f"{items_html}"
            f"</div>"
        )
        with row_cols[day_idx]:
            st.markdown(cell_html, unsafe_allow_html=True)
            label = "선택됨" if d == selected_date else "선택"
            if st.button(label, key=f"pick_{key}", use_container_width=True):
                st.session_state.selected_date = d
                st.rerun()

st.divider()

# ==========================================
# 2. 선택한 날짜의 카페인 섭취 입력 & 목록
# ==========================================
sel_key = selected_date.isoformat()
sel_logs = st.session_state.logs_by_date.get(sel_key, [])

st.subheader(f"✍️ {selected_date.strftime('%Y년 %m월 %d일')} 카페인 입력")

with st.form("calendar_log_form", clear_on_submit=False):
    f1, f2, f3 = st.columns([2, 1, 1])
    with f1:
        drink = st.selectbox("음료 종류", list(BEVERAGE_DATA.keys()))
    with f2:
        count = st.number_input("수량", min_value=1, max_value=20, value=1, step=1)
    with f3:
        drink_time = st.time_input("섭취 시각", value=time(14, 0))

    if st.form_submit_button("달력 날짜에 추가", type="primary", use_container_width=True):
        entry = {
            "id": st.session_state.next_log_id,
            "drink": drink,
            "count": count,
            "mg": BEVERAGE_DATA[drink] * count,
            "drink_time": drink_time,
        }
        st.session_state.next_log_id += 1
        st.session_state.logs_by_date.setdefault(sel_key, []).append(entry)
        st.rerun()

if sel_logs:
    for item in sorted(sel_logs, key=lambda x: x["drink_time"]):
        c_txt, c_del = st.columns([6, 1])
        c_txt.write(
            f"**{item['drink_time'].strftime('%H:%M')}** — {item['drink']} × {item['count']} ({item['mg']} mg)"
        )
        if c_del.button("삭제", key=f"del_{sel_key}_{item['id']}"):
            st.session_state.logs_by_date[sel_key] = [
                x for x in sel_logs if x["id"] != item["id"]
            ]
            st.rerun()
else:
    st.info("이 날짜에 아직 입력한 카페인 기록이 없어요.")

# ==========================================
# 3. 스크롤 하단: 현재 카페인 양 추정치
# ==========================================
st.divider()
st.subheader("🧪 현재 카페인 양 추정치")

now_dt = datetime.combine(selected_date, now_time)
remaining_now_mg = 0.0
total_sel_mg = sum(x["mg"] for x in sel_logs)
recommended_limit = weight * 2.5

for item in sel_logs:
    drink_dt = datetime.combine(selected_date, item["drink_time"])
    elapsed_hours = (now_dt - drink_dt).total_seconds() / 3600.0
    if elapsed_hours >= 0:
        remaining_now_mg += item["mg"] * (0.5 ** (elapsed_hours / HALF_LIFE_HOURS))
    else:
        remaining_now_mg += item["mg"]

conc_mg_per_l = (TARGET_UMOL_L / 1000.0) * CAFFEINE_MOLAR_MASS
threshold_mg = conc_mg_per_l * VOLUME_OF_DISTRIBUTION * weight
est_conc_um
