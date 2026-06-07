import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. 家族金庫密碼鎖 (Security Layer)
# ==========================================
st.set_page_config(page_title="家族資產追蹤系統", layout="wide", page_icon="🛡️")

password = st.text_input("🛡️ 請輸入家族通行碼", type="password")
if password != "change-me": 
    st.warning("請輸入正確密碼以解鎖羅馬帝國資產庫。")
    st.stop() 

st.title("🛡️ 宏觀資產負債矩陣 (Macro Balance Sheet)")

# ==========================================
# 2. 雲端資料庫連線 (Data Layer)
# ==========================================
SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/YOUR_SHEET_ID/pub?output=csv"

@st.cache_data(ttl=60)
def load_data_from_cloud():
    try:
        df_history = pd.read_csv(SHEET_CSV_URL)
        # 確保數值型態正確
        df_history['value_twd'] = pd.to_numeric(df_history['value_twd'], errors='coerce').fillna(0)
        return df_history
    except Exception as e:
        st.error("雲端資料庫連線失敗，請檢查 Google Sheets 網址是否正確。")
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
latest_date_str = df_latest['date'].max()

st.sidebar.header("⚠️ 動態壓力測試模擬器")
st.sidebar.markdown("請設定極端宏觀變數，測試資產韌性：")
vti_drop = st.sidebar.slider("美股板塊 回撤幅度 (%)", min_value=0, max_value=60, value=0, step=5)
usd_twd_drop = st.sidebar.slider("台幣升值 / 美元貶值 (%)", min_value=0, max_value=15, value=0, step=1)

# 計算原始（未受壓）總資產，用以計算風險指標
baseline_total_assets = float(df_latest['value_twd'].sum())

# 複製一份資料進行壓力運算
df_stressed = df_latest.copy()

# 強制將欄位轉為「浮點數(小數)」，打破整數相乘的型別限制
df_stressed['value_twd'] = df_stressed['value_twd'].astype(float)

# 針對不同資產套用匯率與市值打擊
for index, row in df_stressed.iterrows():
    asset_name = str(row['asset_class'])
    if '美股' in asset_name:
        df_stressed.at[index, 'value_twd'] = float(row['value_twd']) * (1 - vti_drop/100) * (1 - usd_twd_drop/100)
    elif any(keyword in asset_name for keyword in ['美金', '美元', '美國']):
        df_stressed.at[index, 'value_twd'] = float(row['value_twd']) * (1 - usd_twd_drop/100)

# 壓力測試後指標計算
total_assets = float(df_stressed['value_twd'].sum())
defense_assets = float(df_stressed[df_stressed['type'] == 'Defense']['value_twd'].sum())
offense_assets = float(df_stressed[df_stressed['type'] == 'Offense']['value_twd'].sum())

defense_ratio = defense_assets / total_assets if total_assets > 0 else 0.0
offense_ratio = offense_assets / total_assets if total_assets > 0 else 0.0

# 🌟 新增動態壓力核心指標
stress_drawdown_val = total_assets - baseline_total_assets  # 壓力回撤絕對金額（負值或零）
stress_drawdown_pct = (stress_drawdown_val / baseline_total_assets * 100) if baseline_total_assets > 0 else 0.0

# ==========================================
# 4. 新增功能：期間動能與外匯曝險分析
# ==========================================
st.markdown("### 📊 核心戰略儀表板")

# 計算外匯曝險 (找出所有含美國/美元/美股的資產)
usd_exposure_val = float(df_latest[df_latest['asset_class'].str.contains('美', na=False)]['value_twd'].sum())
usd_exposure_ratio = usd_exposure_val / baseline_total_assets if baseline_total_assets > 0 else 0.0

# 計算月度/期間損益對比
dates = sorted(df_hist['date'].unique())
delta_val = 0.0
delta_pct = 0.0
prev_date_str = "無"

if len(dates) >= 2:
    prev_date_str = dates[-2] # 取得上一次紀錄的日期
    df_prev = df_hist[df_hist['date'] == prev_date_str]
    prev_total = float(df_prev['value_twd'].sum())
    current_total = baseline_total_assets
    delta_val = current_total - prev_total
    delta_pct = (delta_val / prev_total) * 100 if prev_total > 0 else 0.0

# 🌟 調整 UI 佈局：改為 3x2 雙排指標矩陣，極大化可視性與邏輯分層
st.markdown("#### **【第一層：歷史與現況基準】**")
row1_col1, row1_col2, row1_col3 = st.columns(3)
row1_col1.metric("基準總資產淨值 (TWD)", f"${baseline_total_assets:,.0f}", f"{latest_date_str} 最新基準")
row1_col2.metric(f"較前次紀錄 ({prev_date_str})", f"${delta_val:,.0f}", f"{delta_pct:+.2f}% 期間報酬")
row1_col3.metric("美元資產曝險總額", f"${usd_exposure_val:,.0f}", f"總體佔比 {usd_exposure_ratio*100:.1f}%")

st.markdown("#### **【第二層：動態壓力模擬推演】**")
row2_col1, row2_col2, row2_col3 = st.columns(3)
row2_col1.metric("受壓後資產預估 (TWD)", f"${total_assets:,.0f}", "極端市況模擬值")
row2_col2.metric("模擬壓力市值回撤", f"${stress_drawdown_val:,.0f}", f"{stress_drawdown_pct:.2f}% 預估損益", delta_color="inverse")
row2_col3.metric("受壓後 防禦 / 進攻 佔比", f"{defense_ratio*100:.1f}% / {offense_ratio*100:.1f}%", "動態權重轉移")

st.markdown("---")

# ==========================================
# 5. 展示層：視覺化圖表矩陣
# ==========================================
col_chart1, col_chart2 = st.columns(2)

with col_chart1:
    fig_pie = px.pie(df_stressed, values='value_twd', names='asset_class', 
                 title="資產板塊分布 (含壓力測試推演)",
                 color='type', 
                 color_discrete_map={'Defense':'#4D96FF', 'Offense':'#FF6B6B'},
                 hole=0.4)
    fig_pie.update_traces(textposition='inside', textinfo='percent+label')
    st.plotly_chart(fig_pie, use_container_width=True)

with col_chart2:
    if len(dates) >= 2:
        # 計算各別資產的貢獻度 (最新 - 最舊)
        df_oldest = df_hist[df_hist['date'] == dates[0]][['asset_class', 'value_twd']].rename(columns={'value_twd': 'old_val'})
        df_newest = df_latest[['asset_class', 'value_twd']].rename(columns={'value_twd': 'new_val'})
        df_contrib = pd.merge(df_newest, df_oldest, on='asset_class', how='left').fillna(0)
        df_contrib['growth'] = df_contrib['new_val'] - df_contrib['old_val']
        df_contrib = df_contrib.sort_values('growth')
        
        fig_bar = px.bar(df_contrib, x='growth', y='asset_class', orientation='h',
                         title="資產增長貢獻度 (建帳以來 absolute return)",
                         color='growth', color_continuous_scale=px.colors.diverging.RdYlGn)
        fig_bar.update_layout(coloraxis_showscale=False)
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("需要兩筆以上的歷史日期資料才能繪製增長貢獻度圖表。")

# ==========================================
# 6. 動態再平衡與流動性跑道模組 
# ==========================================
st.markdown("---")
st.markdown("### ⏳ 流動性與再平衡演算法 (Liquidity & Rebalancing)")

col_l1, col_l2 = st.columns(2)

with col_l1:
    # 抓取防禦資產中的流動現金 (自動辨識名稱包含 '現金')
    liquid_cash_df = df_stressed[df_stressed['asset_class'].str.contains('現金', na=False)]
    liquid_cash = float(liquid_cash_df['value_twd'].sum())

    monthly_burn_rate = st.number_input("設定每月定期定額扣款金額 (TWD)", value=55555, step=1000)
    runway_months = liquid_cash / monthly_burn_rate if monthly_burn_rate > 0 else 0.0

    st.metric("可用高流動資金 (各幣別現金總和)", f"${liquid_cash:,.0f}", f"可支撐 {runway_months:.1f} 個月建倉")

with col_l2:
    st.markdown("**系統戰略提示：**")
    # 防禦與進攻的判定
    if offense_ratio > 0.4:
        st.error("🚨 警告：進攻資產突破 40% 防線。建議暫停買入美股，或考慮獲利了結轉入定存/美債。")
    elif offense_ratio < 0.2:
        st.info("💡 提示：進攻資產低於 20% 安全邊際。若市場非理性錯殺，可考慮加速買入。")
    else:
        st.success("✅ 股債比正常：資產結構維持在容錯區間內。")

    # 流動性的判定
    if runway_months > 0 and runway_months < 6:
        st.error("🚨 警告：現金流動性低於 6 個月，定額扣款面臨斷炊風險。")
    elif runway_months > 36:
        st.warning("💡 提示：現金拖累效應過高 (超過 3 年子彈)，資金運用效率偏低。")

# ==========================================
# 7. 繪製歷史軌跡折線圖 (Time Series)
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
