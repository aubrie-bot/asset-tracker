import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. 家族金庫密碼鎖 & 頁面設定 (Security Layer)
# ==========================================
st.set_page_config(page_title="家族資產獨立追蹤系統", layout="wide", page_icon="🛡️")

password = st.text_input("🛡️ 請輸入家族通行碼", type="password")
if password != "change-me": # ⚠️ 可修改為你們家族的專屬密碼
    st.warning("請輸入正確密碼以解鎖羅馬帝國資產庫。")
    st.stop() 

st.title("🛡️ 羅馬帝國：全自動對帳單資產中心")
st.markdown("本系統已完全中斷外部雲端連線，所有數據皆在本地端即時運算，確保絕對隱私。")

# ==========================================
# 2. 輔助數據清洗函式 (Utility)
# ==========================================
def clean_currency_str(val):
    """移除對帳單數字中的引號、逗號與百分比，轉為浮點數"""
    if pd.isna(val): 
        return 0.0
    val_str = str(val).replace(',', '').replace('"', '').replace('%', '').strip()
    try:
        return float(val_str)
    except ValueError:
        return 0.0

# ==========================================
# 3. 側邊欄：動態參數與非證券資產管理層 (Local Data Infrastructure)
# ==========================================
st.sidebar.header("⚙️ 實時數據配置面板")

# 匯率參數
current_usd_twd = st.sidebar.number_input("💵 當前美金兌台幣匯率", value=32.45, step=0.1)
current_jpy_twd = st.sidebar.number_input("💴 當前日幣兌台幣匯率", value=0.21, step=0.01)

# 非證券資產配置器 (以你提供的最新真實數據作為初始預設值)
st.sidebar.markdown("---")
with st.sidebar.expander("🏦 彈性現金與防禦保單配置"):
    cash_twd = st.number_input("台幣彈性現金 (TWD)", value=400000, step=1000)
    cash_usd = st.number_input("美金彈性現金 (USD)", value=15000, step=500)
    cash_jpy = st.number_input("日幣彈性現金 (JPY)", value=200000, step=10000)
    
    ins_usd = st.number_input("投資型美元保單 (USD價值)", value=12000.0, step=500)
    ins_twd_a = st.number_input("投資型台幣保單 A (TWD)", value=300000, step=1000)
    ins_twd_b = st.number_input("投資型台幣保單 B (TWD)", value=600000, step=1000)

with st.sidebar.expander("🔱 美債、黃金與另類投資"):
    bond_usd = st.number_input("美國/公司債券總額 (USD)", value=25000.0, step=500)
    gold_physical = st.number_input("實體黃金現值 (TWD)", value=100000, step=1000)
    gold_fund = st.number_input("黃金基金現值 (TWD)", value=40000, step=1000)
    private_fund = st.number_input("私募基金現值 (TWD)", value=300000, step=5000)

# 壓力測試滑桿
st.sidebar.markdown("---")
st.sidebar.header("⚠️ 動態跨板塊壓力測試")
vti_drop = st.sidebar.slider("全美股持倉 大盤跌幅 (%)", min_value=0, max_value=60, value=0, step=5)
usd_twd_drop = st.sidebar.slider("台幣強勢升值 / 美元貶值 (%)", min_value=0, max_value=15, value=0, step=1)

# ==========================================
# 4. 資料安全導入層 (File Uploader & Parsing)
# ==========================================
st.markdown("### 📥 第一步：匯入原始對帳單檔案")
col_up1, col_up2 = st.columns(2)
with col_up1:
    tw_file = st.file_uploader("📂 請拖曳上傳『台股-證券未實現彙總』CSV", type=['csv'])
with col_up2:
    us_file = st.file_uploader("📂 請拖曳上傳『美股-複委託庫存』CSV", type=['csv'])

# 初始化股票資產計量
tw_stock_current, tw_stock_cost = 0.0, 0.0
us_stock_current, us_stock_cost = 0.0, 0.0
df_combined_micro = pd.DataFrame()

# 解析台股 CSV
if tw_file is not None:
    try:
        df_tw = pd.read_csv(tw_file, encoding='big5')
    except Exception:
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
        tw_stock_current = df_tw_clean['現值(TWD)'].sum()
        tw_stock_cost = df_tw_clean['成本(TWD)'].sum()
        df_combined_micro = pd.concat([df_combined_micro, df_tw_clean], ignore_index=True)

# 解析美股 CSV
if us_file is not None:
    try:
        df_us = pd.read_csv(us_file, encoding='big5')
    except Exception:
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
        us_stock_current = df_us_clean['現值(TWD)'].sum()
        us_stock_cost = df_us_clean['成本(TWD)'].sum()
        df_combined_micro = pd.concat([df_combined_micro, df_us_clean], ignore_index=True)

# ==========================================
# 5. 宏觀資產整合矩陣運算 (Macro Consolidation)
# ==========================================
# 將側邊欄手動輸入的防禦資產換算為台幣現值
cash_twd_total = cash_twd + (cash_usd * current_usd_twd) + (cash_jpy * current_jpy_twd)
insurance_total = (ins_usd * current_usd_twd) + ins_twd_a + ins_twd_b
bond_total = bond_usd * current_usd_twd
gold_total = gold_physical + gold_fund

# 建立宏觀基礎資產表
macro_data = {
    'asset_class': [
        'Cash/彈性現金 (防禦)', 'Insurance/防禦保單 (防禦)', 'Bond/美國債券 (防禦)', 'Gold/黃金避險 (防禦)',
        'Stock/台股總部位 (進攻)', 'Stock/美股總部位 (進攻)', 'Fund/私募基金 (進攻)'
    ],
    'current_val': [cash_twd_total, insurance_total, bond_total, gold_total, tw_stock_current, us_stock_current, private_fund],
    'type': ['Defense', 'Defense', 'Defense', 'Defense', 'Offense', 'Offense', 'Offense']
}
df_macro = pd.DataFrame(macro_data)

# 執行宏觀壓力測試模擬
df_macro_stressed = df_macro.copy()
for index, row in df_macro_stressed.iterrows():
    name = row['asset_class']
    if '美股' in name:
        # 美股部位承受大盤下跌與美元貶值雙重打擊
        df_macro_stressed.at[index, 'current_val'] *= (1 - vti_drop/100) * (1 - usd_twd_drop/100)
    elif '現金' in name:
        # 現金部位中的美金成分受匯率影響 (粗略估計美金現金佔比)
        usd_cash_twd = cash_usd * current_usd_twd
        stressed_usd_cash = usd_cash_twd * (1 - usd_twd_drop/100)
        df_macro_stressed.at[index, 'current_val'] = cash_twd + stressed_usd_cash + (cash_jpy * current_jpy_twd)
    elif any(kw in name for kw in ['保單', '債券']):
        # 美元保單與美債承受匯率打擊
        if '保單' in name:
            usd_ins_twd = ins_usd * current_usd_twd
            df_macro_stressed.at[index, 'current_val'] = (usd_ins_twd * (1 - usd_twd_drop/100)) + ins_twd_a + ins_twd_b
        elif '債券' in name:
            df_macro_stressed.at[index, 'current_val'] *= (1 - usd_twd_drop/100)

# 計算核心 KPI
total_macro_val = df_macro_stressed['current_val'].sum()
defense_macro = df_macro_stressed[df_macro_stressed['type'] == 'Defense']['current_val'].sum()
offense_macro = df_macro_stressed[df_macro_stressed['type'] == 'Offense']['current_val'].sum()

def_ratio = defense_macro / total_macro_val if total_macro_val > 0 else 0
off_ratio = offense_macro / total_macro_val if total_macro_val > 0 else 0

# 美元曝險計算
total_usd_assets = (cash_usd * current_usd_twd) + (ins_usd * current_usd_twd) + bond_total + us_stock_current
usd_exposure_pct = total_usd_assets / df_macro['current_val'].sum() if df_macro['current_val'].sum() > 0 else 0

# ==========================================
# 6. 分頁展示層 (Tabs Rendering)
# ==========================================
st.markdown("---")
tab1, tab2 = st.tabs(["📊 宏觀資產平衡圖 (Macro)", "🔬 證券持倉穿透圖 (Micro)"])

# 分頁一：宏觀
with tab1:
    st.markdown("### 📊 宏觀帝國防線監控")
    
    # KPI 記憶卡
    col_k1, col_k2, col_k3 = st.columns(3)
    col_k1.metric("當前實時總資產 (TWD)", f"${total_macro_val:,.0f}", "含壓力測試聯動")
    col_k2.metric("防禦 / 進攻 水位", f"{def_ratio*100:.1f}% / {off_ratio*100:.1f}%", "戰略目標 70% / 30%")
    col_k3.metric("總美元資產曝險率", f"{usd_exposure_pct*100:.1f}%", "匯率變動敏感區")
    
    st.markdown("---")
    
    col_m_chart1, col_m_chart2 = st.columns([1.2, 1])
    with col_m_chart1:
        fig_macro_pie = px.pie(
            df_macro_stressed, values='current_val', names='asset_class',
            title="全資產板塊分布（支持左側大盤/匯率滑桿即時連動）",
            color='type', color_discrete_map={'Defense':'#4D96FF', 'Offense':'#FF6B6B'}, hole=0.4
        )
        fig_macro_pie.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_macro_pie, use_container_width=True)
        
    with col_m_chart2:
        st.markdown("**🛡️ 風控防禦與再平衡演算法建議：**")
        if off_ratio > 0.4:
            st.error("🚨 警告：證券與進攻資產大幅增值，佔比突破 40% 防線。建議暫停加碼股市，或執行再平衡將利潤移至美債定存。")
        elif off_ratio < 0.2:
            st.info("💡 提示：進攻部位跌破 20% 安全邊際。市場可能遭遇系統性非理性錯殺，建倉跑道安全，建議加速定期定額。")
        else:
            st.success("✅ 狀態安全：防禦核心穩固維持在 70% 附近，資產結構健康，持續維持 36 個月定額紀律。")
            
        # 流動性計算
        monthly_burn = 55555
        runway = cash_twd_total / monthly_burn if monthly_burn > 0 else 0
        st.markdown("---")
        st.markdown(f"**⏳ 流動性跑道動態評估：**")
        st.info(f"當前可用總現金（台/美/日折合）共 **${cash_twd_total:,.0f}** 元，在不變賣任何保單與股票的前提下，可完全支撐你的美股建倉計畫高達 **{runway:.1f} 個月**。彈藥極度充沛！")

# 分頁二：微觀對帳單解析
with tab2:
    if df_combined_micro.empty:
        st.warning("請在上方上傳『台股對帳單』或『美股複委託對帳單』以解鎖個股微觀解析圖表。")
    else:
        st.markdown("### 🔬 持倉火力分布矩陣 (Treemap)")
        
        df_combined_micro['未實現損益(TWD)'] = df_combined_micro['現值(TWD)'] - df_combined_micro['成本(TWD)']
        
        # 繪製股票樹狀圖
        fig_tree = px.treemap(
            df_combined_micro, 
            path=[px.Constant("全證券持倉總量"), '市場', '標的名稱'], 
            values='現值(TWD)',
            color='報酬率(%)',
            color_continuous_scale=px.colors.diverging.RdYlGn,
            color_continuous_midpoint=0,
            title="區塊面積大小代表『台幣現值』，紅綠顏色代表『個股未實現報酬率』"
        )
        fig_tree.update_traces(textinfo="label+value+percent parent")
        st.plotly_chart(fig_tree, use_container_width=True)
        
        # 持倉明細
        st.markdown("### 📋 券商合併數據清單")
        st.dataframe(
            df_combined_micro.style.format({
                '現值(TWD)': '{:,.0f}', 
                '成本(TWD)': '{:,.0f}', 
                '未實現損益(TWD)': '{:,.0f}',
                '報酬率(%)': '{:+.2f}%'
            }), 
            use_container_width=True
        )
