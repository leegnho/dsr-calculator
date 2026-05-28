import streamlit as st
import pandas as pd
import math

st.set_page_config(page_title="생애최초 주담대 계산기", page_icon="🏠", layout="wide")

st.title("🏠 생애최초 주택담보대출 계산기")
st.caption("LTV + DSR 기준으로 실제 받을 수 있는 한도와 월 상환액을 계산합니다")

# ── 유틸 함수 ────────────────────────────────────────────────────────────────

def monthly_payment(principal: float, annual_rate: float, months: int, method: str) -> float:
    if principal <= 0 or months <= 0:
        return 0.0
    r = annual_rate / 100 / 12
    if method == "원리금균등상환":
        if r == 0:
            return principal / months
        return principal * r * (1 + r) ** months / ((1 + r) ** months - 1)
    elif method == "원금균등상환":
        return principal / months + (principal / 2) * r  # 평균 기준
    else:  # 만기일시상환
        return principal * r if r > 0 else 0.0


def max_principal_from_payment(payment: float, annual_rate: float, months: int, method: str) -> float:
    if payment <= 0 or months <= 0:
        return 0.0
    r = annual_rate / 100 / 12
    if method == "원리금균등상환":
        if r == 0:
            return payment * months
        return payment * ((1 + r) ** months - 1) / (r * (1 + r) ** months)
    elif method == "원금균등상환":
        d = 1 / months + r / 2
        return payment / d if d > 0 else 0.0
    else:
        return payment / r if r > 0 else 0.0


def build_schedule(principal: float, annual_rate: float, months: int, method: str) -> pd.DataFrame:
    r = annual_rate / 100 / 12
    rows = []
    balance = principal
    total_payment = monthly_payment(principal, annual_rate, months, method)

    for m in range(1, months + 1):
        interest = balance * r
        if method == "원리금균등상환":
            principal_part = total_payment - interest
        elif method == "원금균등상환":
            principal_part = principal / months
            total_payment = principal_part + interest
        else:
            principal_part = principal if m == months else 0
            total_payment = interest if m < months else principal + interest
        balance -= principal_part
        rows.append({
            "회차": m,
            "납입액 (만원)": round(total_payment / 10000, 1),
            "원금 (만원)": round(principal_part / 10000, 1),
            "이자 (만원)": round(interest / 10000, 1),
            "잔액 (만원)": round(max(balance, 0) / 10000, 1),
        })
    return pd.DataFrame(rows)


# ═══════════════════════════════════════════════════════════════════════════
# STEP 1 : 주택 정보
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("## 1️⃣ 주택 정보")

col1, col2, col3 = st.columns(3)
with col1:
    home_price = st.number_input("매매가 (만원)", 0, 500000, 50000, 1000,
                                 help="실제 매매계약 금액을 입력하세요")
with col2:
    region = st.selectbox(
        "지역 구분",
        ["투기과열지구", "조정대상지역", "비규제지역"],
        help="서울 대부분·일부 수도권 = 투기과열지구",
    )
with col3:
    home_type = st.selectbox("주택 유형", ["아파트", "빌라/연립", "단독주택"])

# ── 생애최초 LTV ─────────────────────────────────────────────────────────
# 2023.1.3 규제완화 기준: 생애최초는 지역 관계없이 LTV 80%
LTV_FIRST = 0.80

# 9억 초과분은 LTV 60% 적용 (은행권 자체 한도)
nine_bil = 90000 * 10000
if home_price * 10000 <= nine_bil:
    ltv_limit_amount = home_price * 10000 * LTV_FIRST
else:
    ltv_limit_amount = nine_bil * LTV_FIRST + (home_price * 10000 - nine_bil) * 0.60

# 디딤돌 / 보금자리 단순 안내용 최고한도
DIDIMDOL_CAP = 30000 * 10000   # 3억
BOGEUMJARI_CAP = 50000 * 10000  # 5억 (특례보금자리론)

col_ltv1, col_ltv2, col_ltv3 = st.columns(3)
with col_ltv1:
    st.metric("적용 LTV", "80% (생애최초)", help="9억 초과분은 60% 적용")
with col_ltv2:
    st.metric("LTV 기준 최대 대출", f"{ltv_limit_amount / 10000:,.0f} 만원")
with col_ltv3:
    min_equity = home_price - ltv_limit_amount / 10000
    st.metric("최소 자기자본 (LTV 기준)", f"{min_equity:,.0f} 만원", help="매매가 − LTV 한도")

st.markdown("#### 💵 보유 자금 및 희망 대출금")
col1, col2, col3 = st.columns(3)
with col1:
    own_funds = st.number_input(
        "보유 자금 (만원)",
        min_value=0,
        max_value=home_price,
        value=min(int(home_price * 0.3), home_price),
        step=100,
        help="내가 직접 납입할 자기자본 (계약금 + 중도금 + 잔금에 쓸 현금)",
    )
with col2:
    needed_loan = home_price - own_funds
    st.metric("필요 대출금", f"{needed_loan:,.0f} 만원", help="매매가 − 보유 자금")
with col3:
    equity_ratio = own_funds / home_price * 100 if home_price > 0 else 0
    ltv_actual = needed_loan / home_price * 100 if home_price > 0 else 0
    st.metric("실질 LTV", f"{ltv_actual:.1f}%",
              delta="LTV 한도 초과" if ltv_actual > 80 else f"한도 여유 {80 - ltv_actual:.1f}%p",
              delta_color="inverse" if ltv_actual > 80 else "normal")

if own_funds < min_equity:
    st.error(f"보유 자금이 최소 자기자본({min_equity:,.0f}만원)보다 부족합니다. LTV 한도를 초과합니다.")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════
# STEP 2 : 소득 및 기존 부채
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("## 2️⃣ 소득 및 기존 부채")

col1, col2 = st.columns(2)
with col1:
    income = st.number_input("연소득 (만원)", 0, 100000, 5000, 100,
                              help="세전 연간 총소득")
with col2:
    existing_monthly = st.number_input(
        "기존 부채 월 상환액 (만원)",
        0.0, 10000.0, 0.0, 10.0,
        help="이 주담대 외 신용대출·카드론 등 현재 납부 중인 원리금 합계",
    )

DSR_LIMIT = 0.40
max_monthly_total = income * 10000 * DSR_LIMIT / 12
dsr_available_monthly = max(max_monthly_total - existing_monthly * 10000, 0)

col1, col2, col3 = st.columns(3)
with col1:
    st.metric("DSR 40% 기준 월 한도", f"{max_monthly_total / 10000:,.1f} 만원")
with col2:
    st.metric("기존 부채 차감 후 여력", f"{dsr_available_monthly / 10000:,.1f} 만원")
with col3:
    cur_dsr = (existing_monthly * 10000 * 12) / (income * 10000) * 100 if income > 0 else 0
    st.metric("현재 DSR", f"{cur_dsr:.1f}%", delta=f"여력 {40 - cur_dsr:.1f}%p", delta_color="normal")

st.divider()

# ═══════════════════════════════════════════════════════════════════════════
# STEP 3 : 대출 조건
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("## 3️⃣ 대출 조건")

col1, col2, col3 = st.columns(3)
with col1:
    rate = st.number_input("연이율 (%)", 0.1, 15.0, 4.0, 0.1, format="%.2f")
with col2:
    period_yr = st.number_input("대출기간 (년)", 1, 50, 30, 1)
with col3:
    method = st.selectbox("상환방식", ["원리금균등상환", "원금균등상환", "만기일시상환"])

months = period_yr * 12

st.divider()

# ═══════════════════════════════════════════════════════════════════════════
# STEP 4 : 결과
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("## 4️⃣ 결과")

# DSR 기준 최대 대출금액
dsr_limit_amount = max_principal_from_payment(dsr_available_monthly, rate, months, method)

# 희망 대출금 = 매매가 - 보유자금 (원 단위)
desired_loan = needed_loan * 10000

# 실제 실행 대출금 = min(희망, LTV 한도, DSR 한도)
actual_loan = min(desired_loan, ltv_limit_amount, dsr_limit_amount)

# 제한 요인 표시
limits = {"희망 대출금": desired_loan, "LTV 한도": ltv_limit_amount, "DSR 한도": dsr_limit_amount}
binding = min(limits, key=limits.get)

# ── 3방향 비교 ────────────────────────────────────────────────────────────
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric(
        "희망 대출금",
        f"{desired_loan / 10000:,.0f} 만원",
        delta="매매가 − 보유자금",
        delta_color="off",
    )
with col2:
    st.metric(
        "LTV 한도",
        f"{ltv_limit_amount / 10000:,.0f} 만원",
        delta="← 제한" if binding == "LTV 한도" else ("충족 ✓" if ltv_limit_amount >= desired_loan else None),
        delta_color="inverse" if binding == "LTV 한도" else "normal",
    )
with col3:
    st.metric(
        "DSR 한도",
        f"{dsr_limit_amount / 10000:,.0f} 만원",
        delta="← 제한" if binding == "DSR 한도" else ("충족 ✓" if dsr_limit_amount >= desired_loan else None),
        delta_color="inverse" if binding == "DSR 한도" else "normal",
    )
with col4:
    st.metric(
        "실제 실행 대출금",
        f"{actual_loan / 10000:,.0f} 만원",
        delta=f"{binding}이 상한선",
        delta_color="off",
    )

if binding == "LTV 한도":
    st.warning(f"담보 기준(LTV)이 제한 요인입니다. 보유 자금을 {(desired_loan - ltv_limit_amount) / 10000:,.0f}만원 더 준비하면 희망 대출금 충족 가능합니다.")
elif binding == "DSR 한도":
    st.warning(f"소득 기준(DSR 40%)이 제한 요인입니다. 대출기간을 늘리거나 기존 부채를 줄이면 한도가 올라갑니다.")
else:
    st.success("보유 자금과 소득 기준 모두 충족합니다. 희망 대출금 전액 실행 가능합니다.")

st.markdown("---")

# ── 월 상환액 상세 ────────────────────────────────────────────────────────
actual_monthly = monthly_payment(actual_loan, rate, months, method)
total_repay = actual_monthly * months
total_interest = total_repay - actual_loan
final_dsr = (actual_monthly * 12 + existing_monthly * 10000 * 12) / (income * 10000) * 100 if income > 0 else 0

st.markdown("### 월 상환액 상세")
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.metric("실행 대출금", f"{actual_loan / 10000:,.0f} 만원")
with col2:
    st.metric("월 납입액", f"{actual_monthly / 10000:,.1f} 만원")
with col3:
    st.metric("총 납입 이자", f"{total_interest / 10000:,.0f} 만원")
with col4:
    st.metric("총 상환액 (원금+이자)", f"{total_repay / 10000:,.0f} 만원")
with col5:
    st.metric(
        "대출 후 DSR",
        f"{final_dsr:.1f}%",
        delta="적합" if final_dsr <= 40 else "한도 초과",
        delta_color="normal" if final_dsr <= 40 else "inverse",
    )

# ── 자금 구성 요약 ─────────────────────────────────────────────────────────
st.markdown("### 자금 조달 계획")
col1, col2 = st.columns(2)
with col1:
    fund_data = pd.DataFrame({
        "구분": ["보유 자금 (자기자본)", "대출금"],
        "금액 (만원)": [own_funds, actual_loan / 10000],
    })
    st.bar_chart(fund_data.set_index("구분"))
with col2:
    shortfall = home_price - own_funds - actual_loan / 10000
    st.markdown(f"""
| 항목 | 금액 |
|------|------|
| 매매가 | **{home_price:,} 만원** |
| 보유 자금 | {own_funds:,} 만원 |
| 실행 대출금 | {actual_loan / 10000:,.0f} 만원 |
| **잔여 부족액** | **{"없음 ✓" if shortfall <= 0 else f"{shortfall:,.0f} 만원 부족"}** |
    """)

st.divider()

# ═══════════════════════════════════════════════════════════════════════════
# STEP 5 : 시뮬레이션
# ═══════════════════════════════════════════════════════════════════════════
st.markdown("## 5️⃣ 시뮬레이션")

tab1, tab2, tab3 = st.tabs(["금리별 월 납입액", "기간별 월 납입액", "상환 스케줄"])

with tab1:
    st.caption("대출금액 고정, 금리 변화에 따른 월 납입액 변화")
    rates_range = [r / 10 for r in range(5, 101)]  # 0.5% ~ 10.0%
    sim1 = pd.DataFrame({
        "금리 (%)": rates_range,
        "월 납입액 (만원)": [monthly_payment(actual_loan, r, months, method) / 10000 for r in rates_range],
        "DSR (%)": [
            (monthly_payment(actual_loan, r, months, method) * 12 + existing_monthly * 10000 * 12)
            / (income * 10000) * 100 if income > 0 else 0
            for r in rates_range
        ],
    })
    # 현재 금리 강조
    st.line_chart(sim1.set_index("금리 (%)")[["월 납입액 (만원)"]])
    safe = sim1[sim1["DSR (%)"] <= 40]
    if not safe.empty:
        st.success(f"DSR 40% 유지 가능한 최대 금리: **{safe['금리 (%)'].max():.1f}%**")
    st.dataframe(
        sim1[sim1["금리 (%)"].isin([2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 7.0, 8.0])]
        .style.format({"금리 (%)": "{:.1f}", "월 납입액 (만원)": "{:,.1f}", "DSR (%)": "{:.1f}"}),
        use_container_width=True, hide_index=True,
    )

with tab2:
    st.caption("대출금액·금리 고정, 기간 변화에 따른 월 납입액 변화")
    periods = list(range(5, 51, 5))
    sim2 = pd.DataFrame({
        "기간 (년)": periods,
        "월 납입액 (만원)": [monthly_payment(actual_loan, rate, y * 12, method) / 10000 for y in periods],
        "총 이자 (만원)": [
            (monthly_payment(actual_loan, rate, y * 12, method) * y * 12 - actual_loan) / 10000
            for y in periods
        ],
    })
    st.line_chart(sim2.set_index("기간 (년)")[["월 납입액 (만원)"]])
    st.dataframe(
        sim2.style.format({"월 납입액 (만원)": "{:,.1f}", "총 이자 (만원)": "{:,.0f}"}),
        use_container_width=True, hide_index=True,
    )

with tab3:
    st.caption(f"실제 최대 대출 {actual_loan / 10000:,.0f}만원 / {rate}% / {period_yr}년 / {method} 기준")
    if actual_loan > 0:
        schedule = build_schedule(actual_loan, rate, months, method)
        # 연도별 요약
        schedule["연차"] = ((schedule["회차"] - 1) // 12) + 1
        yearly = schedule.groupby("연차").agg(
            연간납입액=("납입액 (만원)", "sum"),
            연간원금=("원금 (만원)", "sum"),
            연간이자=("이자 (만원)", "sum"),
            기말잔액=("잔액 (만원)", "last"),
        ).reset_index()
        yearly.columns = ["연차", "연간 납입액 (만원)", "연간 원금 (만원)", "연간 이자 (만원)", "연말 잔액 (만원)"]
        st.dataframe(
            yearly.style.format({c: "{:,.1f}" for c in yearly.columns if c != "연차"}),
            use_container_width=True, hide_index=True,
        )
        with st.expander("월별 상환 스케줄 전체 보기"):
            st.dataframe(schedule, use_container_width=True, hide_index=True)
    else:
        st.info("대출 가능 금액이 0입니다. 소득과 주택가를 확인해 주세요.")

st.divider()

# ── 정책 대출 안내 ──────────────────────────────────────────────────────────
with st.expander("📋 생애최초 정책 대출 상품 비교"):
    hp = home_price * 10000
    st.markdown(f"""
| 상품 | 주택가격 한도 | 소득 한도 | LTV | 금리 | 대출 한도 |
|------|------------|---------|-----|------|---------|
| **디딤돌대출** (생애최초) | 5억 이하 | 부부합산 8,500만원 이하 | 80% | 2.15~3.00% | 3억 |
| **특례보금자리론** | 9억 이하 | 제한 없음 | 80% | 4%대 | 5억 |
| **은행 자체 주담대** | 제한 없음 | 제한 없음 (DSR 적용) | 80% | 시장금리 | DSR 범위 내 |

> 현재 매매가 **{home_price:,}만원** 기준:
> - 디딤돌 해당 여부: {"✅ 5억 이하" if hp <= 50000 * 10000 else "❌ 5억 초과"}
> - 특례보금자리론 해당 여부: {"✅ 9억 이하" if hp <= 90000 * 10000 else "❌ 9억 초과"}

*실제 심사는 금융기관별 내부 기준에 따라 다를 수 있습니다.*
    """)

st.divider()
st.markdown(
    "<div style='text-align:center; color:gray; font-size:0.85rem;'>Made by <strong>Geunho Lee</strong> aka Jose</div>",
    unsafe_allow_html=True,
)
