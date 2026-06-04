import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. 家族金庫密碼鎖 (Security Layer)
# ==========================================
st.set_page_config(page_title="家族資產追蹤系統", layout="wide")

password = st.text_input("🛡️ 請輸入家族通行碼", type="password")
if password != "change-me": 
    st.warning("請輸入正確密碼以解鎖羅馬帝國資產庫。")
    st.stop() 

st.title("🛡️ 宏觀資產負債矩陣 (Macro Balance Sheet)")

# ==========================================
# 2. 雲端資料庫連線 (Data Layer)
# ==========================================
# ⚠️ 請將下方的網址替換為你真實的 Google Sheets CSV 網址
SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/YOUR_SHEET_ID/pub?output=csv"

@st.cache_data(ttl=60)
def load_data_from_cloud():
    try:
        df_history = pd.read_csv(SHEET_CSV_URL)
        return df_history
    except Exception as e:
        st.error("雲端資料庫連線失敗，請檢查 Google Sheets 網址是否正確且已發布為 CSV。")
        st.stop()

df_hist = load_data_from_cloud()

if df_hist.empty:
    st.info("目前雲端帳本尚無資料，請至 Google 試算表輸入第一筆數據。")
    st.stop()

# ==========================================
# 3. 處理最新狀態與壓力測試 (Logic Layer)
# ==========================================
# 找出每種資產最新日期的紀錄
df_latest = df_hist.sort_values('date').groupby('asset_class').tail(1)

st.sidebar.header("⚠️ 動態壓力測試模擬器")
st.sidebar.markdown("請設定極端宏觀變數，測試資產韌性：")
vti_drop = st.sidebar.slider("美股 (VTI) 回撤幅度 (%)", min_value=0, max_value=60, value=0, step=5)
usd_twd_drop = st.sidebar.slider("台幣升值 / 美元貶值 (%)", min_value=0, max_value=15, value=0, step=1)

# 複製一份資料進行壓力運算
df_stressed = df_latest.copy()

# 針對不同資產套用匯率與市值打擊
for index, row in df_stressed.iterrows():
    if 'VTI' in row['asset_class']:
        # 承受股價下跌與匯兌雙重損失
        df_stressed.at[index, 'value_twd'] = row['value_twd'] * (1 - vti_drop/100) * (1 - usd_twd_drop/100)
    elif 'SGOV' in row['asset_class']:
        # 美元防禦資產僅承受匯兌損失
        df_stressed.at[index, 'value_twd'] = row['value_twd'] * (1 - usd_twd_drop/100)

total_assets = df_stressed['value_twd'].sum()
defense_assets = df_stressed[df_stressed['type'] == 'Defense']['value_twd'].sum()
offense_assets = df_stressed[df_stressed['type'] == 'Offense']['value_twd'].sum()

defense_ratio = defense_assets / total_assets if total_assets > 0 else 0
offense_ratio = offense_assets / total_assets if total_assets > 0 else 0

# ==========================================
# 4. 展示層：核心指標與圓餅圖 (UI Layer)
# ==========================================
st.markdown("### 系統即時淨值與水位")
col1, col2, col3 = st.columns(3)
col1.metric("總資產淨值 (TWD)", f"${total_assets:,.0f}")
col2.metric("防禦部位佔比 (目標 70%)", f"{defense_ratio*100:.1f}%")
col3.metric("進攻部位佔比 (目標 30%)", f"{offense_ratio*100:.1f}%")

st.markdown("---")

fig_pie = px.pie(df_stressed, values='value_twd', names='asset_class', 
             title="壓力測試後資產板塊分布",
             color='type', 
             color_discrete_map={'Defense':'#4D96FF', 'Offense':'#FF6B6B'},
             hole=0.4)
fig_pie.update_traces(textposition='inside', textinfo='percent+label')
st.plotly_chart(fig_pie, use_container_width=True)

# 動態再平衡演算法建議
st.markdown("### 動態再平衡演算法建議")
if offense_ratio > 0.4:
    st.error("🚨 警告：進攻資產佔比突破 40% 防線。建議暫停買入 VTI，或準備獲利了結。")
elif offense_ratio < 0.2:
    st.info("💡 提示：進攻資產佔比低於 20% 安全邊際。市場若遭遇錯殺，可考慮加速買入。")
else:
    st.success("✅ 狀態正常：目前資產結構維持在容錯區間內，請持續執行定期定額紀律。")

# ==========================================
# 5. 流動性跑道模組 (Liquidity Runway)
# ==========================================
st.markdown("---")
st.markdown("### ⏳ 流動性跑道與建倉消耗率 (Liquidity Runway)")

monthly_burn_rate = st.number_input("設定每月定期定額扣款金額 (TWD)", value=55555, step=1000)

# 抓取防禦資產中的流動現金 (假設名稱包含 Cash 或 SGOV)
liquid_cash_df = df_stressed[df_stressed['asset_class'].str.contains('Cash|SGOV', case=False, na=False)]
liquid_cash = liquid_cash_df['value_twd'].sum()

runway_months = liquid_cash / monthly_burn_rate if monthly_burn_rate > 0 else 0

col4, col5 = st.columns(2)
col4.metric("可用流動資金 (TWD)", f"${liquid_cash:,.0f}")
col5.metric("剩餘建倉跑道 (月)", f"{runway_months:.1f} 個月")

if runway_months > 0:
    if runway_months < 6:
        st.error("🚨 警告：現金流動性低於 6 個月。請注意後續資金活水。")
    elif runway_months > 36:
        st.warning("💡 提示：現金拖累效應過高 (超過 3 年子彈)。")
    else:
        st.success(f"✅ 彈藥充足：現金流可支撐平穩建倉 {runway_months:.1f} 個月。")

# ==========================================
# 6. 繪製歷史軌跡折線圖 (Time Series)
# ==========================================
st.markdown("---")
st.markdown("### 📈 帝國擴張軌跡 (Time Series History)")

df_total = df_hist.groupby('date')['value_twd'].sum().reset_index()
df_total['asset_class'] = 'Total Assets (總資產)'
    
fig_line = px.line(df_hist, x='date', y='value_twd', color='asset_class', 
                   title="資產淨值歷史走勢", markers=True)
fig_line.add_scatter(x=df_total['date'], y=df_total['value_twd'], mode='lines+markers', 
                     name='Total Assets (總資產)', line=dict(color='black', width=4, dash='dash'))
st.plotly_chart(fig_line, use_container_width=True)
