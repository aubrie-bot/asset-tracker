import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. 家族金庫密碼鎖 & 頁面設定
# ==========================================
st.set_page_config(page_title="家族資產追蹤系統", layout="wide", page_icon="🛡️")

password = st.text_input("🛡️ 請輸入家族通行碼", type="password")
if password != "change-me": 
    st.warning("請輸入正確密碼以解鎖羅馬帝國資產庫。")
    st.stop() 

st.title("🛡️ 家族辦公室：全維度資產解析")

# 建立雙分頁架構
tab_macro, tab_micro = st.tabs(["📊 宏觀帝國視角 (Macro)", "🔬 微觀戰場解析 (Micro - 對帳單剖析)"])

# ==========================================
# 分頁一：宏觀帝國視角 (Macro) - 沿用 Google Sheets
# ==========================================
with tab_macro:
    # ⚠️ 請替換為你真實的 Google Sheets CSV 網址
    SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/YOUR_SHEET_ID/pub?output=csv"
    
    @st.cache_data(ttl=60)
    def load_data_from_cloud():
        try:
            df_history = pd.read_csv(SHEET_CSV_URL)
            df_history['value_twd'] = pd.to_numeric(df_history['value_twd'], errors='coerce').fillna(0)
            return df_history
        except Exception:
            return pd.DataFrame()
            
    df_hist = load_data_from_cloud()
    
    if df_hist.empty:
        st.error("雲端資料庫連線失敗，請檢查網址。")
    else:
        df_latest = df_hist.sort_values('date').groupby('asset_class').tail(1)
        
        st.sidebar.header("⚠️ 動態壓力測試模擬器")
        vti_drop = st.sidebar.slider("美股板塊 回撤幅度 (%)", min_value=0, max_value=60, value=0, step=5)
        usd_twd_drop = st.sidebar.slider("台幣升值 / 美元貶值 (%)", min_value=0, max_value=15, value=0, step=1)
        
        df_stressed = df_latest.copy()
        df_stressed['value_twd'] = df_stressed['value_twd'].astype(float)
        
        for index, row in df_stressed.iterrows():
            asset_name = str(row['asset_class'])
            if '美股' in asset_name:
                df_stressed.at[index, 'value_twd'] = float(row['value_twd']) * (1 - vti_drop/100) * (1 - usd_twd_drop/100)
            elif any(keyword in asset_name for keyword in ['美金', '美元', '美國']):
                df_stressed.at[index, 'value_twd'] = float(row['value_twd']) * (1 - usd_twd_drop/100)
                
        total_assets = df_stressed['value_twd'].sum()
        defense_assets = df_stressed[df_stressed['type'] == 'Defense']['value_twd'].sum()
        offense_assets = df_stressed[df_stressed['type'] == 'Offense']['value_twd'].sum()
        
        defense_ratio = defense_assets / total_assets if total_assets > 0 else 0
        offense_ratio = offense_assets / total_assets if total_assets > 0 else 0
        
        col1, col2, col3 = st.columns(3)
        col1.metric("總資產淨值 (TWD)", f"${total_assets:,.0f}")
        col2.metric("防禦 / 進攻 佔比", f"{defense_ratio*100:.1f}% / {offense_ratio*100:.1f}%")
        
        usd_exposure_val = df_latest[df_latest['asset_class'].str.contains('美', na=False)]['value_twd'].sum()
        usd_exposure_ratio = usd_exposure_val / df_latest['value_twd'].sum() if df_latest['value_twd'].sum() > 0 else 0
        col3.metric("美元資產曝險佔比", f"{usd_exposure_ratio*100:.1f}%")
        
        st.markdown("---")
        
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            fig_pie = px.pie(df_stressed, values='value_twd', names='asset_class', 
                         title="資產板塊分布 (含壓力測試)",
                         color='type', color_discrete_map={'Defense':'#4D96FF', 'Offense':'#FF6B6B'}, hole=0.4)
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with col_c2:
            df_total_line = df_hist.groupby('date')['value_twd'].sum().reset_index()
            fig_line = px.line(df_total_line, x='date', y='value_twd', title="帝國淨值擴張軌跡", markers=True)
            st.plotly_chart(fig_line, use_container_width=True)

# ==========================================
# 分頁二：微觀戰場解析 (Micro) - 解析上傳的 CSV
# ==========================================
with tab_micro:
    st.markdown("### 🔬 匯入券商底層對帳單")
    st.markdown("請上傳你的 `證券未實現彙總` (台股) 與 `複委託庫存` (美股) CSV 檔案。系統將自動進行清洗與估值穿透。")
    
    # 動態匯率設定
    current_usd_twd = st.number_input("設定當前美金兌台幣匯率 (用於計算複委託真實台幣現值)", value=32.45, step=0.1)
    
    col_up1, col_up2 = st.columns(2)
    with col_up1:
        tw_file = st.file_uploader("📂 上傳台股對帳單 (CSV)", type=['csv'])
    with col_up2:
        us_file = st.file_uploader("📂 上傳美股複委託對帳單 (CSV)", type=['csv'])
        
    def clean_currency_str(val):
        """清洗券商數字中的逗號與引號，轉換為浮點數"""
        if pd.isna(val): return 0.0
        return float(str(val).replace(',', '').replace('"', '').strip())
        
    df_combined = pd.DataFrame()
    
    # 處理台股資料
    if tw_file is not None:
        try:
            # 台灣券商匯出常為 big5 編碼
            df_tw = pd.read_csv(tw_file, encoding='big5')
        except:
            df_tw = pd.read_csv(tw_file, encoding='utf-8')
            
        if '股票名稱' in df_tw.columns and '現值' in df_tw.columns:
            df_tw_clean = pd.DataFrame({
                '標的名稱': df_tw['股票名稱'],
                '市場': '台股 (TWD)',
                '現值(TWD)': df_tw['現值'].apply(clean_currency_str),
                '成本(TWD)': df_tw['付出成本'].apply(clean_currency_str),
                '報酬率(%)': df_tw['報酬率'].astype(str).str.replace('%','').astype(float)
            })
            df_combined = pd.concat([df_combined, df_tw_clean], ignore_index=True)

    # 處理美股資料
    if us_file is not None:
        try:
            df_us = pd.read_csv(us_file, encoding='big5')
        except:
            df_us = pd.read_csv(us_file, encoding='utf-8')
            
        if '代號' in df_us.columns and '現值' in df_us.columns:
            df_us_clean = pd.DataFrame({
                '標的名稱': df_us['代號'] + " (" + df_us['股票名稱'] + ")",
                '市場': '美股 (USD轉換)',
                # 美股市值乘上動態匯率
                '現值(TWD)': df_us['現值'].apply(clean_currency_str) * current_usd_twd,
                '成本(TWD)': df_us['庫存成本'].apply(clean_currency_str) * current_usd_twd,
                '報酬率(%)': df_us['報酬率'].apply(clean_currency_str)
            })
            df_combined = pd.concat([df_combined, df_us_clean], ignore_index=True)
            
    # 渲染微觀圖表
    if not df_combined.empty:
        st.markdown("---")
        st.markdown("### 🗺️ 個股火力分布矩陣 (Treemap)")
        
        # 計算總未實現損益
        df_combined['未實現損益(TWD)'] = df_combined['現值(TWD)'] - df_combined['成本(TWD)']
        
        fig_tree = px.treemap(
            df_combined, 
            path=[px.Constant("總股票部位"), '市場', '標的名稱'], 
            values='現值(TWD)',
            color='報酬率(%)',
            color_continuous_scale=px.colors.diverging.RdYlGn,
            color_continuous_midpoint=0,
            title="區塊大小代表『現值』，顏色紅綠代表『報酬率』"
        )
        fig_tree.update_traces(textinfo="label+value+percent parent")
        st.plotly_chart(fig_tree, use_container_width=True)
        
        # 顯示詳細數據表
        st.markdown("### 📋 底層持倉明細表")
        st.dataframe(
            df_combined.style.format({
                '現值(TWD)': '{:,.0f}', 
                '成本(TWD)': '{:,.0f}', 
                '未實現損益(TWD)': '{:,.0f}',
                '報酬率(%)': '{:+.2f}%'
            }), 
            use_container_width=True
        )
