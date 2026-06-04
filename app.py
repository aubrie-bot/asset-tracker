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

# 複製一份資料進行壓力運算
df_stressed = df_latest.copy()

# 【演算法升級】針對動態標籤進行匯率與市值精準打擊
for index, row in df_stressed.iterrows():
    asset_name = str(row['asset_class'])
    if '美股' in asset_name:
        # 承受股價下跌與匯兌雙重損失
        df_stressed.at[index, 'value_twd'] *= (1 - vti_drop/100) * (1 - usd_twd_drop/100)
    elif any(keyword in asset_name for keyword in ['美金', '美元', '美國']):
        # 美元防禦資產僅承受匯兌損失
        df_stressed.at[index, 'value_twd'] *= (1 - usd_twd_drop/100)

total_assets = df_stressed['value_twd'].sum()
defense_assets = df_stressed[df_stressed['type'] == 'Defense']['value_twd'].sum()
offense_assets = df_stressed[df_stressed['type'] == 'Offense']['value_twd'].sum()

defense_ratio = defense_assets / total_assets if total_assets
