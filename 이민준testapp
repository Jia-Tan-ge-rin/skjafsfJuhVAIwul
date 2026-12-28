import math
from datetime import date, datetime, time, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(page_title="카페인 캘린더", page_icon="📅", layout="centered")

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

# 날짜별 기록 저장소: { "YYYY-MM-DD": [ {id, drink, count, mg, drink_time}, ... ] }
if "logs_by_date" not in st.session_state:
    st.session_state.logs_by_date = {}
if "selected_date" not in st.session_state:
    st.session_state.selected_date = date.today()
if "next_log_id" not in st.session_state:
    st.session_state.next_log_id = 1

st.title("📅 카페인 캘린더 (단일 화면)")
st.caption("※ 음료 함량, 분포 용적(0.6 L/kg, 예시 값), 반감기(5.0시간, 예시 값)는 실제 측정치가 아닙니다.")

# ==========================================
# [상단 요약 영역] 몸무게 & 현재 시각 기준 잔여 카페인
# ==========================================
top_left, top_right = st.columns([1, 2])
with top_left:
    weight = st.number_input("몸무게 (kg)", min_value=30.0, max_value=150.0, value=60.0, step=1.0)
with top_right:
    now_time = st.time_input("현재 시각 (테스트용 조절 가능)", value=datetime.now().time().replace(second=0, microsecond=0))

selected_date: date = st.session_state.selected_date
date_key = selected_date.isoformat()
day_logs = st.session_state.logs_by_date.get(date_key, [])

now_dt = datetime.combine(selected_date, now_time)
total_day_mg = sum(item["mg"] for item in day_logs)
recommended_limit = weight * 2.5

# 현재 시각 기준 잔여 카페인 계산 (선택한 날짜의 기록 기준)
remaining_now_mg = 0.0
for item in day_logs:
    drink_dt = datetime.combine(selected_date, item["drink_time"])
    elapsed_hours = (now_dt - drink_dt).total_seconds() / 3600.0
    if elapsed_hours >= 0:
        remaining_now_mg += item["mg"] * (0.5 ** (elapsed_hours / HALF_LIFE_HOURS))
    else:
        # 아직 마시기 전 예정 기록이면 그대로 포함
        remaining_now_mg += item["mg"]

# 7.3 μmol/L -> mg/L -> 체내 기준량(mg)
conc_mg_per_l = (TARGET_UMOL_L / 1000.0) * CAFFEINE_MOLAR_MASS
threshold_mg = conc_mg_per_l * VOLUME_OF_DISTRIBUTION * weight

m1, m2, m3 = st.columns(3)
m1.metric("현재 체내 잔여량", f"{remaining_now_mg:.1f} mg")
m2.metric("선택 날짜 총 섭취", f"{total_day_mg:.1f} mg")
m3.metric("일일 권장 한도", f"{recommended_limit:.1f} mg")

if total_day_mg > recommended_limit:
    st.warning(f"선택한 날({date_key}) 섭취량이 권장량을 {(total_day_mg - recommended_limit):.1f} mg 초과했어요.")

st.divider()

# ==========================================
# [달력 영역] 날짜 선택 (화면 이동 없음)
# ==========================================
st.subheader("1. 날짜 선택")
picked_date = st.date_input(
    "달력에서 날짜를 고르세요 (선택한 날짜가 강조 표시됩니다)",
    value=selected_date,
    key="calendar_picker",
)
if picked_date != st.session_state.selected_date:
    st.session_state.selected_date = picked_date
    st.rerun()

st.write(f"선택된 날짜: **{st.session_state.selected_date.strftime('%Y년 %m월 %d일')}**")

# ==========================================
# [입력 영역] 그날 마신 음료 여러 개 추가
# ==========================================
st.subheader("2. 그날 카페인 기록 추가")
with st.form("add_caffeine_form", clear_on_submit=False):
    c1, c2, c3 = st.columns([2, 1, 1])
    with c1:
        drink = st.selectbox("음료 종류", list(BEVERAGE_DATA.keys()))
    with c2:
        count = st.number_input("수량", min_value=1, max_value=20, value=1, step=1)
    with c3:
        drink_time = st.time_input("섭취 시각", value=time(14, 0))

    submitted = st.form_submit_button("이 날짜에 추가", type="primary", use_container_width=True)
    if submitted:
        mg = BEVERAGE_DATA[drink] * count
        new_entry = {
            "id": st.session_state.next_log_id,
            "drink": drink,
            "count": count,
            "mg": mg,
            "drink_time": drink_time,
        }
        st.session_state.next_log_id += 1
        st.session_state.logs_by_date.setdefault(date_key, []).append(new_entry)
        st.rerun()

# ==========================================
# [기록 목록 & 삭제]
# ==========================================
st.subheader("3. 저장된 기록")
day_logs = st.session_state.logs_by_date.get(date_key, [])
if not day_logs:
    st.info("아직 이 날짜에 저장된 카페인 기록이 없어요.")
else:
    # 시간순 정렬
    sorted_logs = sorted(day_logs, key=lambda x: x["drink_time"])
    for item in sorted_logs:
        col_txt, col_btn = st.columns([5, 1])
        col_txt.write(
            f"- **{item['drink_time'].strftime('%H:%M')}** | {item['drink']} × {item['count']} ({item['mg']} mg)"
        )
        if col_btn.button("삭제", key=f"del_{date_key}_{item['id']}"):
            st.session_state.logs_by_date[date_key] = [
                x for x in day_logs if x["id"] != item["id"]
            ]
            st.rerun()

# ==========================================
# [그래프 & 취침 예상] 같은 화면 하단
# ==========================================
st.divider()
st.subheader("4. 현재 시각 이후 잔여 카페인 & 권장 취침 시각")

if remaining_now_mg <= threshold_mg:
    st.success(
        f"현재 잔여량({remaining_now_mg:.1f} mg)이 기준치({threshold_mg:.1f} mg, 7.3 μM 예시 계산) 이하예요."
    )
    hours_to_wait = 0.0
else:
    hours_to_wait = HALF_LIFE_HOURS * math.log2(remaining_now_mg / threshold_mg)
    bedtime_dt = now_dt + timedelta(hours=hours_to_wait)
    st.info(
        f"기준치({threshold_mg:.1f} mg) 아래로 내려가려면 약 **{hours_to_wait:.1f}시간**이 필요해요. "
        f"예상 권장 취침 시각: **{bedtime_dt.strftime('%H:%M')}**"
    )

if day_logs:
    horizon_hours = max(2.0, math.ceil(hours_to_wait * 2) / 2.0)
    steps = int(horizon_hours * 2)
    rows = []
    for i in range(steps + 1):
        t_h = i * 0.5
        t_dt = now_dt + timedelta(hours=t_h)
        val = 0.0
        for item in day_logs:
            drink_dt = datetime.combine(selected_date, item["drink_time"])
            elapsed = (t_dt - drink_dt).total_seconds() / 3600.0
            if elapsed >= 0:
                val += item["mg"] * (0.5 ** (elapsed / HALF_LIFE_HOURS))
            else:
                val += item["mg"]
        rows.append({
            "시각": t_dt.strftime("%H:%M"),
            "예상 체내 카페인 (mg)": round(val, 2),
            "기준선 (mg)": round(threshold_mg, 2),
        })
    chart_df = pd.DataFrame(rows).set_index("시각")
    st.line_chart(chart_df)
