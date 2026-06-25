import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. 家族金庫密碼鎖 & 頁面基本設定 (Security Layer)
# ==========================================
st.set_page_config(page_title="家族資產追蹤系統", layout="wide", page_icon="🛡️")

password = st.text_input("🛡️ 請輸入家族通行碼", type="password")
if password != "change-me": # ⚠️ 請修改為你們家族的專屬密碼
    st.warning("請輸入正確密碼以解鎖羅馬帝國資產庫。")
    st.stop() 

st.title("🛡️ 家族辦公室：全維度資產解析")

# 建立雙分頁架構，分離宏觀與微觀視角
tab_macro, tab_micro = st.tabs(["📊 宏觀帝國視角 (Macro)", "🔬 微觀戰場解析 (Micro - 對帳單剖析)"])

# ==========================================
# 2. 輔助函式庫 (Utility Functions)
# ==========================================
def clean_currency_str(val):
    """工程級數據清洗：移除對帳單數字中的引號、逗號與百分比符號，轉換為乾淨的浮點數"""
    if pd.isna(val): 
        return 0.0
    val_str = str(val).replace(',', '').replace('"', '').replace('%', '').strip()
    try:
        return float(val_str)
    except ValueError:
        return 0.0

# ==========================================
# 分頁一：宏觀帝國視角 (Macro) - 連結 Google Sheets
# ==========================================
with tab_macro:
    # ⚠️ 請將下方的網址替換為你真實的 Google Sheets CSV 網址
    SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/YOUR_SHEET_ID/pub?output=csv"
    
    @st.cache_data(ttl=60) # 快取 60 秒，防禦頻繁重新整理導致 Google 封鎖 API
    def load_data_from_cloud():
        try:
            df_history = pd.read_csv(SHEET_CSV_URL)
            df_history['value_twd'] = pd.to_numeric(df_history['value_twd'], errors='coerce').fillna(0)
            return df_history
        except Exception:
            return pd.DataFrame()
            
    df_hist = load_data_from_cloud()
    
    if df_hist.empty:
        st.error("❌ 雲端資料庫連線失敗，請確認你的 Google 試算表是否已正確發布為 CSV，且網址無誤。")
    else:
        # 取得各資產最新一期的切片數據
        df_latest = df_hist.sort_values('date').groupby('asset_class').tail(1)
        latest_date_str = df_latest['date'].max()
        
        # 側邊欄壓力測試面板
        st.sidebar.header("⚠️ 動態壓力測試模擬器")
        st.sidebar.markdown("模擬極端宏觀黑天鵝事件，評估資產最大防禦力：")
        vti_drop = st.sidebar.slider("美股持倉板塊 大盤跌幅 (%)", min_value=0, max_value=60, value=0, step=5)
        usd_twd_drop = st.sidebar.slider("台幣強勢升值 / 美元貶值 (%)", min_value=0, max_value=15, value=0, step=1)
        
        # 複製數據進行壓力推演，並將欄位升級為浮點數型態，防止型別衝突
        df_stressed = df_latest.copy()
        df_stressed['value_twd'] = df_stressed['value_twd'].astype(float)
        
        for index, row in df_stressed.iterrows():
            asset_name = str(row['asset_class'])
            if '美股' in asset_name:
                # 美股資產承受股價下跌與匯率波動的雙重打擊
                df_stressed.at[index, 'value_twd'] = float(row['value_twd']) * (1 - vti_drop/100) * (1 - usd_twd_drop/100)
            elif any(keyword in asset_name for keyword in ['美金', '美元', '美國']):
                # 美元防禦型資產（如美元保單、美債現金）僅承受匯兌損失
                df_stressed.at[index, 'value_twd'] = float(row['value_twd']) * (1 - usd_twd_drop/100)
                
        # 計算防禦率與曝險指標
        total_assets = df_stressed['value_twd'].sum()
        defense_assets = df_stressed[df_stressed['type'] == 'Defense']['value_twd'].sum()
        offense_assets = df_stressed[df_stressed['type'] == 'Offense']['value_twd'].sum()
        
        defense_ratio = defense_assets / total_assets if total_assets > 0 else 0
        offense_ratio = offense_assets / total_assets if total_assets > 0 else 0
        
        # 計算歷史月度/期間變化 (歸因分析)
        dates = sorted(df_hist['date'].unique())
        delta_val = 0
        delta_pct = 0
        prev_date_str = "無"

        if len(dates) >= 2:
            prev_date_str = dates[-2]
            df_prev = df_hist[df_hist['date'] == prev_date_str]
            prev_total = df_prev['value_twd'].sum()
            current_total = df_latest['value_twd'].sum()
            delta_val = current_total - prev_total
            delta_pct = (delta_val / prev_total) * 100 if prev_total > 0 else 0
            
        usd_exposure_val = df_latest[df_latest['asset_class'].str.contains('美', na=False)]['value_twd'].sum()
        usd_exposure_ratio = usd_exposure_val / df_latest['value_twd'].sum() if df_latest['value_twd'].sum() > 0 else 0
        
        # 渲染頂部核心 KPI 卡片
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("總資產淨值 (TWD)", f"${total_assets:,.0f}", f"{latest_date_str} 基準")
        col2.metric(f"較前次紀錄 ({prev_date_str})", f"${delta_val:,.0f}", f"{delta_pct:+.2f}% 期間報酬")
        col3.metric("防禦 / 進攻 水位", f"{defense_
