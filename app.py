import streamlit as st
import pandas as pd
import plotly.express as px

# 1. 家族金庫密碼鎖 (Security Layer)
st.set_page_config(page_title="家族資產追蹤系統", layout="wide")

# 簡單的防護牆
password = st.text_input("🛡️ 請輸入家族通行碼", type="password")
if password != "change-me": # 請把 change-me 換成你們家專屬的密碼
    st.warning("請輸入正確密碼以解鎖羅馬帝國資產庫。")
    st.stop() # 密碼錯誤，立刻停止渲染下方所有內容

st.title("🛡️ 宏觀資產負債矩陣 (Macro Balance Sheet)")

# 2. 雲端資料庫連線 (Data Layer)
# 把剛才複製的 Google Sheets CSV 網址貼在下方的引號內
SHEET_CSV_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1v...你的專屬網址.../pub?output=csv"

@st.cache_data(ttl=60) # 快取 60 秒，避免頻繁抓取
def load_data_from_cloud():
    try:
        df_history = pd.read_csv(SHEET_CSV_URL)
        return df_history
    except Exception as e:
        st.error("雲端資料庫連線失敗，請檢查網址是否正確。")
        st.stop()

df_hist = load_data_from_cloud()

# 3. 處理最新狀態 (Logic Layer)
# 找出每種資產最新日期的紀錄
df_latest = df_hist.sort_values('date').groupby('asset_class').tail(1)

# 接續你原本的核心邏輯...
# (這裡放入你原本寫好的 df_stressed 計算、圓餅圖、流動性跑道等程式碼)
# ...

# 4. 繪製歷史軌跡折線圖
st.markdown("---")
st.markdown("### 📈 帝國擴張軌跡 (Time Series History)")

if not df_hist.empty:
    df_total = df_hist.groupby('date')['value_twd'].sum().reset_index()
    df_total['asset_class'] = 'Total Assets (總資產)'
    
    fig_line = px.line(df_hist, x='date', y='value_twd', color='asset_class', 
                       title="資產淨值歷史走勢", markers=True)
    fig_line.add_scatter(x=df_total['date'], y=df_total['value_twd'], mode='lines+markers', 
                         name='Total Assets (總資產)', line=dict(color='black', width=4, dash='dash'))
    st.plotly_chart(fig_line, use_container_width=True)