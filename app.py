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
        col3.metric("防禦 / 進攻 水位", f"{defense_ratio*100:.1f}% / {offense_ratio*100:.1f}%", f"戰略目標 70% / 30%")
        col4.metric("美元資產曝險佔比", f"{usd_exposure_ratio*100:.1f}%", "外匯匯率敏感區", delta_color="off")
        
        st.markdown("---")
        
        # 繪製宏觀板塊視覺化
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            fig_pie = px.pie(df_stressed, values='value_twd', names='asset_class', 
                         title="宏觀資產分布比例 (含滑桿壓力測試聯動)",
                         color='type', color_discrete_map={'Defense':'#4D96FF', 'Offense':'#FF6B6B'}, hole=0.4)
            fig_pie.update_traces(textposition='inside', textinfo='percent+label')
            st.plotly_chart(fig_pie, use_container_width=True)
            
        with col_c2:
            if len(dates) >= 2:
                df_oldest = df_hist[df_hist['date'] == dates[0]][['asset_class', 'value_twd']].rename(columns={'value_twd': 'old_val'})
                df_newest = df_latest[['asset_class', 'value_twd']].rename(columns={'value_twd': 'new_val'})
                df_contrib = pd.merge(df_newest, df_oldest, on='asset_class', how='left').fillna(0)
                df_contrib['growth'] = df_contrib['new_val'] - df_contrib['old_val']
                df_contrib = df_contrib.sort_values('growth')
                
                fig_bar = px.bar(df_contrib, x='growth', y='asset_class', orientation='h',
                                 title="各板塊財富增長貢獻度 (建帳日以來之絕對報酬 TWD)",
                                 color='growth', color_continuous_scale=px.colors.diverging.RdYlGn)
                fig_bar.update_layout(coloraxis_showscale=False)
                st.plotly_chart(fig_bar, use_container_width=True)
            else:
                st.info("💡 提示：在 Google 試算表輸入第二個日期以上的歷史數據後，系統將自動解鎖增長貢獻度長條圖。")

        # 流動性跑道演算法
        st.markdown("---")
        st.markdown("### ⏳ 流動性安全跑道 (Liquidity & Rebalancing Runway)")
        col_l1, col_l2 = st.columns(2)
        
        with col_l1:
            liquid_cash_df = df_stressed[df_stressed['asset_class'].str.contains('現金', na=False)]
            liquid_cash = liquid_cash_df['value_twd'].sum()
            monthly_burn_rate = st.number_input("設定每月 VTI 定期定額計畫扣款金額 (TWD)", value=55555, step=1000)
            runway_months = liquid_cash / monthly_burn_rate if monthly_burn_rate > 0 else 0
            st.metric("可動用高流動性資金庫 (各幣別現金加總)", f"${liquid_cash:,.0f}", f"可支撐既定定額策略 {runway_months:.1f} 個月")
            
        with col_l2:
            st.markdown("**家族辦公室風控建議：**")
            if offense_ratio > 0.4:
                st.error("🚨 警告：進攻資產佔比突破 40% 安全上限。建議暫停買入美股，或執行再平衡將獲利鎖定至美元債/定存。")
            elif offense_ratio < 0.2:
                st.info("💡 提示：進攻資產低於 20% 安全下限。市場可能過度恐慌出現非理性錯殺，建議動用後備彈藥加碼。")
            else:
                st.success("✅ 結構健全：目前的股債比例完全在既定的 70/30 風控容錯區間內。")

            if 0 < runway_months < 6:
                st.error("🚨 警告：流動現金短缺，建倉跑道少於 6 個月，定期定額戰略面臨斷炊風險。")
            elif runway_months > 36:
                st.warning("💡 提示：現金拖累效應 (Cash Drag) 過高，資金閒置超過 3 年，建議逢低適度提升建倉速度。")

        # 歷史軌跡折線圖
        st.markdown("---")
        st.markdown("### 📈 帝國擴張軌跡 (Time Series History)")
        df_total_line = df_hist.groupby('date')['value_twd'].sum().reset_index()
        df_total_line['asset_class'] = 'Total Assets (總資產)'
        
        fig_line = px.line(df_hist, x='date', y='value_twd', color='asset_class', title="各類資產淨值歷史走勢", markers=True)
        fig_line.add_scatter(x=df_total_line['date'], y=df_total_line['value_twd'], mode='lines+markers', 
                             name='Total Assets (總資產)', line=dict(color='black', width=4, dash='dash'))
        st.plotly_chart(fig_line, use_container_width=True)

# ==========================================
# 分頁二：微觀戰場解析 (Micro) - 解析上傳的對帳單 CSV
# ==========================================
with tab_micro:
    st.markdown("### 🔬 證券底層持倉精確剖析")
    st.markdown("直接將你的券商原始數據轉化為戰術地圖。請上傳你的 `證券未實現彙總`（台股）與 `複委託庫存`（美股）檔案：")
    
    current_usd_twd = st.number_input("設定當前結算美金匯率", value=32.45, step=0.1)
    
    col_up1, col_up2 = st.columns(2)
    with col_up1:
        tw_file = st.file_uploader("📂 上傳台股原始對帳單 (CSV)", type=['csv'])
    with col_up2:
        us_file = st.file_uploader("📂 上傳美股複委託原始對帳單 (CSV)", type=['csv'])
        
    df_combined = pd.DataFrame()
    
    # 處理台股對帳單
    if tw_file is not None:
        try:
            df_tw = pd.read_csv(tw_file, encoding='big5')
        except Exception:
            # 🛡️ 核心修復點：如果 big5 失敗，先執行 seek(0) 歸零流指標，再以 utf-8 讀取，完美消滅 EmptyDataError
            tw_file.seek(0)
            df_tw = pd.read_csv(tw_file, encoding='utf-8')
            
        if '股票名稱' in df_tw.columns and '現值' in df_tw.columns:
            df_tw_clean = pd.DataFrame({
                '標的名稱': df_tw['股票名稱'].astype(str).str.replace('"', ''),
                '市場': '台股 (TWD)',
                '現值(TWD)': df_tw['現值'].apply(clean_currency_str),
                '成本(TWD)': df_tw['付出成本'].apply(clean_currency_str),
                '報酬率(%)': df_tw['報酬率'].apply(clean_currency_str)
            })
            df_combined = pd.concat([df_combined, df_tw_clean], ignore_index=True)

    # 處理美股複委託對帳單
    if us_file is not None:
        try:
            df_us = pd.read_csv(us_file, encoding='big5')
        except Exception:
            # 🛡️ 核心修復點：同理，防止美股檔案因為編碼切換而拋出空資料異常
            us_file.seek(0)
            df_us = pd.read_csv(us_file, encoding='utf-8')
            
        if '代號' in df_us.columns and '現值' in df_us.columns:
            df_us_clean = pd.DataFrame({
                '標的名稱': df_us['代號'].astype(str).str.replace('"', '') + " (" + df_us['股票名稱'].astype(str).str.replace('"', '') + ")",
                '市場': '複委託美股 (USD)',
                '現值(TWD)': df_us['現值'].apply(clean_currency_str) * current_usd_twd,
                '成本(TWD)': df_us['庫存成本'].apply(clean_currency_str) * current_usd_twd,
                '報酬率(%)': df_us['報酬率'].apply(clean_currency_str)
            })
            df_combined = pd.concat([df_combined, df_us_clean], ignore_index=True)
            
    # 持倉視覺化矩陣渲染
    if not df_combined.empty:
        st.markdown("---")
        st.markdown("### 🗺️ 全球個股持倉火力分布矩陣 (Portfolio Treemap)")
        
        df_combined['未實現損益(TWD)'] = df_combined['現值(TWD)'] - df_combined['成本(TWD)']
        
        # 繪製樹狀圖
        fig_tree = px.treemap(
            df_combined, 
            path=[px.Constant("全證券持倉總量"), '市場', '標的名稱'], 
            values='現值(TWD)',
            color='報酬率(%)',
            color_continuous_scale=px.colors.diverging.RdYlGn,
            color_continuous_midpoint=0,
            title="區塊面積大小代表『台幣真實市值』，紅綠顏色深淺代表『個股未實現報酬率』"
        )
        fig_tree.update_traces(textinfo="label+value+percent parent")
        st.plotly_chart(fig_tree, use_container_width=True)
        
        #持倉明細清單
        st.markdown("### 📋 家族基金持倉細部明細表")
        st.dataframe(
            df_combined.style.format({
                '現值(TWD)': '{:,.0f}', 
                '成本(TWD)': '{:,.0f}', 
                '未實現損益(TWD)': '{:,.0f}',
                '報酬率(%)': '{:+.2f}%'
            }), 
            use_container_width=True
        )
