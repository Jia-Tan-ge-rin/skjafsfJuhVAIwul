import math
from datetime import datetime, time, timedelta
import pandas as pd
import streamlit as st

st.set_page_config(page_title="카페인 & 수면 계산기", page_icon="☕")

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

if "page" not in st.session_state:
    st.session_state.page = 1


def go_to(page_num: int) -> None:
    st.session_state.page = page_num


# ==========================================
# [1번 화면] 음료, 수량, 몸무게, 섭취 시간 입력
# ==========================================
if st.session_state.page == 1:
    st.title("☕ 카페인 입력하기")
    st.write("오늘 마신 음료와 몸무게, 섭취 시간을 입력하고 확인을 눌러주세요.")

    weight = st.number_input("몸무게 (kg)", min_value=30.0, max_value=150.0, value=60.0, step=1.0)
    drink = st.selectbox("마신 음료 종류", list(BEVERAGE_DATA.keys()))
    count = st.number_input("수량 (개/잔)", min_value=1, max_value=20, value=1, step=1)
    drink_time = st.time_input("섭취 시간", value=time(14, 0))

    st.caption("※ 음료별 카페인 함량은 실제 제품과 다를 수 있는 '예시 값'입니다.")

    if st.button("확인", type="primary", use_container_width=True):
        st.session_state.weight = weight
        st.session_state.drink = drink
        st.session_state.count = count
        st.session_state.drink_time = drink_time
        go_to(2)
        st.rerun()

# ==========================================
# [2번 화면] 메뉴 선택
# ==========================================
elif st.session_state.page == 2:
    st.title("🔍 무엇을 계산할까요?")
    st.info(
        f"**입력 정보:** {st.session_state.weight}kg | "
        f"{st.session_state.drink} {st.session_state.count}개 | "
        f"{st.session_state.drink_time.strftime('%H:%M')} 섭취"
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("카페인 섭취량 계산", use_container_width=True):
            go_to(3)
            st.rerun()
    with col2:
        if st.button("취침시간 계산", use_container_width=True):
            go_to(4)
            st.rerun()

    st.write("")
    if st.button("← 1번 화면(다시 입력하기)"):
        go_to(1)
        st.rerun()

# ==========================================
# [3번 화면] 카페인 섭취량 vs 일일 권장량 비교
# ==========================================
elif st.session_state.page == 3:
    st.title("📊 카페인 섭취량 결과")

    drink = st.session_state.drink
    count = st.session_state.count
    weight = st.session_state.weight

    total_caffeine = BEVERAGE_DATA[drink] * count
    recommended_limit = weight * 2.5

    col1, col2 = st.columns(2)
    col1.metric("내 일일 권장량 (최대)", f"{recommended_limit:.1f} mg")
    col2.metric("오늘 섭취한 카페인", f"{total_caffeine:.1f} mg")

    if total_caffeine <= recommended_limit:
        remain = recommended_limit - total_caffeine
        st.success(f"✅ 권장량 이하입니다! 앞으로 **{remain:.1f} mg** 더 마실 수 있어요.")
    else:
        over = total_caffeine - recommended_limit
        st.error(f"⚠️ 권장량을 **{over:.1f} mg** 초과했습니다! 오늘은 더 이상 마시지 않는 게 좋아요.")

    st.divider()
    if st.button("← 2번 화면(선택 메뉴)으로 돌아가기"):
        go_to(2)
        st.rerun()

# ==========================================
# [4번 화면] 취침시간 계산 + 체내 카페인 양 그래프
# ==========================================
elif st.session_state.page == 4:
    st.title("🌙 취침시간 계산")

    weight = st.session_state.weight
    drink = st.session_state.drink
    count = st.session_state.count
    drink_time = st.session_state.drink_time

    total_caffeine = BEVERAGE_DATA[drink] * count

    # 1) 7.3 μmol/L -> mg/L -> 체내 허용 카페인 양(mg)
    conc_mg_per_l = (TARGET_UMOL_L / 1000.0) * CAFFEINE_MOLAR_MASS
    threshold_mg = conc_mg_per_l * VOLUME_OF_DISTRIBUTION * weight

    # 2) 기준치 이하로 내려가는 데 걸리는 시간 계산
    base_dt = datetime.combine(datetime.today(), drink_time)
    if total_caffeine <= threshold_mg:
        hours_to_wait = 0.0
        bedtime_dt = base_dt
        st.success(
            f"지금 바로 자도 기준치({threshold_mg:.1f} mg) 이하예요! "
            f"권장 취침 시각: **{bedtime_dt.strftime('%H:%M')}**"
        )
    else:
        hours_to_wait = HALF_LIFE_HOURS * math.log2(total_caffeine / threshold_mg)
        bedtime_dt = base_dt + timedelta(hours=hours_to_wait)
        st.info(
            f"기준치({threshold_mg:.1f} mg) 아래로 내려가려면 약 **{hours_to_wait:.1f}시간**이 필요해요.\n"
            f"권장 취침 시각: **{bedtime_dt.strftime('%H:%M')}**"
        )

    col1, col2 = st.columns(2)
    col1.metric("기준 체내 카페인 양 (7.3 μM)", f"{threshold_mg:.1f} mg")
    col2.metric("섭취 직후 카페인 양", f"{total_caffeine:.1f} mg")
    st.caption(
        f"※ 분포 용적 {VOLUME_OF_DISTRIBUTION} L/kg, 반감기 {HALF_LIFE_HOURS}시간은 '예시 값'입니다."
    )

    # 3) 섭취 시각 ~ 권장 취침 시각까지 30분 간격 데이터 생성
    steps = max(1, int(math.ceil(hours_to_wait * 2)))
    records = []
    for i in range(steps + 1):
        t_hours = min(i * 0.5, hours_to_wait)
        current_dt = base_dt + timedelta(hours=t_hours)
        remaining_mg = total_caffeine * (0.5 ** (t_hours / HALF_LIFE_HOURS))
        records.append({
            "시간": current_dt.strftime("%H:%M"),
            "체내 카페인 양 (mg)": round(remaining_mg, 2),
            "기준선 (mg)": round(threshold_mg, 2),
        })

    df = pd.DataFrame(records).set_index("시간")
    st.subheader("시간대별 체내 카페인 예상량")
    st.line_chart(df)

    st.divider()
    if st.button("← 2번 화면(선택 메뉴)으로 돌아가기"):
        go_to(2)
        st.rerun()
