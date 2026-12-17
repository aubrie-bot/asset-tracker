import streamlit as st
import pandas as pd
import plotly.express as px

# ==========================================
# 1. Page Configuration
# ==========================================
st.set_page_config(page_title="Roman Empire: Independent Family Asset Tracker", layout="wide", page_icon="🛡️")

st.title("🛡️ Roman Empire: Automated Statement Asset Hub")
st.markdown("All data is processed locally in real time to ensure privacy.")

# ==========================================
# 2. Data Cleaning Helper
# ==========================================
def clean_currency_str(val):
    if pd.isna(val):
        return 0.0
    val_str = str(val).replace(',', '').replace('"', '').replace('%', '').strip()
    try:
        return float(val_str)
    except ValueError:
        return 0.0

# ==========================================
# 3. Sidebar: Live Data & Stress Configuration
# ==========================================
st.sidebar.header("⚙️ Live Data Configuration")

current_usd_twd = st.sidebar.number_input("💵 Current USD/TWD Exchange Rate", value=32.45, step=0.1)
current_jpy_twd = st.sidebar.number_input("💴 Current JPY/TWD Exchange Rate", value=0.21, step=0.01)

st.sidebar.markdown("---")
with st.sidebar.expander("🏦 Flexible Cash & Defensive Policies"):
    cash_twd = st.number_input("Flexible Cash (TWD)", value=400000, step=1000)
    cash_usd = st.number_input("Flexible Cash (USD)", value=15000, step=500)
    cash_jpy = st.number_input("Flexible Cash (JPY)", value=200000, step=10000)

    ins_usd = st.number_input("Investment-Linked Policy (USD Value)", value=12000.0, step=500.0)
    ins_twd_a = st.number_input("Investment-Linked Policy A (TWD)", value=300000, step=1000)
    ins_twd_b = st.number_input("Investment-Linked Policy B (TWD)", value=600000, step=1000)

with st.sidebar.expander("🔱 Bonds, Gold & Alternatives"):
    bond_usd = st.number_input("US / Corporate Bonds Total (USD)", value=25000.0, step=500.0)
    gold_physical = st.number_input("Physical Gold Value (TWD)", value=100000, step=1000)
    gold_fund = st.number_input("Gold Fund Value (TWD)", value=40000, step=1000)
    private_fund = st.number_input("Private Equity / Fund Value (TWD)", value=300000, step=5000)

st.sidebar.markdown("---")
st.sidebar.header("⚠️ Dynamic Cross-Sector Stress Test")
vti_drop = st.sidebar.slider("US Equities Market Drawdown (%)", min_value=0, max_value=60, value=0, step=5)
usd_twd_drop = st.sidebar.slider("TWD Appreciation / USD Depreciation (%)", min_value=0, max_value=15, value=0, step=1)

# ==========================================
# 4. Two-Tab Layout
# ==========================================
st.markdown("---")
tab_macro, tab_micro = st.tabs(["📊 Macro Asset Balance (Macro)", "🔬 Securities Penetration (Micro)"])

# Initialize default variables
tw_stock_current, us_stock_current = 0.0, 0.0
df_combined_micro = pd.DataFrame()

# ==========================================
# 5. Micro Tab: Statement Parsing
# ==========================================
with tab_micro:
    st.markdown("### 📥 Step 1: Import Raw Brokerage Statements")
    col_up1, col_up2 = st.columns(2)
    with col_up1:
        tw_file = st.file_uploader("📂 Drag & drop 'TW Equities - Unrealized Summary' CSV", type=['csv'])
    with col_up2:
        us_file = st.file_uploader("📂 Drag & drop 'US Equities - Sub-brokerage Holdings' CSV", type=['csv'])

    if tw_file is not None:
        try:
            df_tw = pd.read_csv(tw_file, encoding='big5')
        except Exception:
            tw_file.seek(0)
            df_tw = pd.read_csv(tw_file, encoding='utf-8')

        if '股票名稱' in df_tw.columns and '現值' in df_tw.columns:
            df_tw_clean = pd.DataFrame({
                'Security': df_tw['股票名稱'].astype(str).str.replace('"', ''),
                'Market': 'TW Equities (TWD)',
                'Market Value (TWD)': df_tw['現值'].apply(clean_currency_str),
                'Cost Basis (TWD)': df_tw['付出成本'].apply(clean_currency_str),
                'Return (%)': df_tw['報酬率'].apply(clean_currency_str)
            })
            tw_stock_current = df_tw_clean['Market Value (TWD)'].sum()
            df_combined_micro = pd.concat([df_combined_micro, df_tw_clean], ignore_index=True)
        else:
            st.warning("TW equities CSV missing expected columns ('股票名稱', '現值').")

    if us_file is not None:
        try:
            df_us = pd.read_csv(us_file, encoding='big5')
        except Exception:
            us_file.seek(0)
            df_us = pd.read_csv(us_file, encoding='utf-8')

        if '代號' in df_us.columns and '現值' in df_us.columns:
            df_us_clean = pd.DataFrame({
                'Security': df_us['代號'].astype(str).str.replace('"', '') + " (" + df_us['股票名稱'].astype(str).str.replace('"', '') + ")",
                'Market': 'US Sub-brokerage (USD)',
                'Market Value (TWD)': df_us['現值'].apply(clean_currency_str) * current_usd_twd,
                'Cost Basis (TWD)': df_us['庫存成本'].apply(clean_currency_str) * current_usd_twd,
                'Return (%)': df_us['報酬率'].apply(clean_currency_str)
            })
            us_stock_current = df_us_clean['Market Value (TWD)'].sum()
            df_combined_micro = pd.concat([df_combined_micro, df_us_clean], ignore_index=True)
        else:
            st.warning("US equities CSV missing expected columns ('代號', '現值').")

# ==========================================
# 6. Macro Tab: Empire Asset Map
# ==========================================
with tab_macro:
    st.markdown("### 📊 Macro Defense Line Monitoring")

    cash_twd_total = cash_twd + (cash_usd * current_usd_twd) + (cash_jpy * current_jpy_twd)
    insurance_total = (ins_usd * current_usd_twd) + ins_twd_a + ins_twd_b
    bond_total = bond_usd * current_usd_twd
    gold_total = gold_physical + gold_fund

    macro_data = {
        'asset_class': [
            'Flexible Cash (Defense)', 'Defensive Policies (Defense)', 'Bonds (Defense)', 'Gold Hedge (Defense)',
            'TW Equities (Offense)', 'US Equities (Offense)', 'Private Funds (Offense)'
        ],
        'current_val': [cash_twd_total, insurance_total, bond_total, gold_total, tw_stock_current, us_stock_current, private_fund],
        'type': ['Defense', 'Defense', 'Defense', 'Defense', 'Offense', 'Offense', 'Offense']
    }
    df_macro = pd.DataFrame(macro_data)

    df_macro_stressed = df_macro.copy()
    df_macro_stressed['current_val'] = df_macro_stressed['current_val'].astype(float)

    for index, row in df_macro_stressed.iterrows():
        name = row['asset_class']
        if 'US Equities' in name:
            df_macro_stressed.at[index, 'current_val'] = float(row['current_val']) * (1 - vti_drop / 100) * (1 - usd_twd_drop / 100)
        elif 'Flexible Cash' in name:
            usd_cash_twd = cash_usd * current_usd_twd
            stressed_usd_cash = usd_cash_twd * (1 - usd_twd_drop / 100)
            df_macro_stressed.at[index, 'current_val'] = cash_twd + stressed_usd_cash + (cash_jpy * current_jpy_twd)
        elif 'Defensive Policies' in name:
            usd_ins_twd = ins_usd * current_usd_twd
            df_macro_stressed.at[index, 'current_val'] = (usd_ins_twd * (1 - usd_twd_drop / 100)) + ins_twd_a + ins_twd_b
        elif 'Bonds' in name:
            df_macro_stressed.at[index, 'current_val'] = float(row['current_val']) * (1 - usd_twd_drop / 100)

    total_macro_val = df_macro_stressed['current_val'].sum()
    defense_macro = df_macro_stressed[df_macro_stressed['type'] == 'Defense']['current_val'].sum()
    offense_macro = df_macro_stressed[df_macro_stressed['type'] == 'Offense']['current_val'].sum()

    def_ratio = defense_macro / total_macro_val if total_macro_val > 0 else 0
    off_ratio = offense_macro / total_macro_val if total_macro_val > 0 else 0

    total_usd_assets = (cash_usd * current_usd_twd) + (ins_usd * current_usd_twd) + bond_total + us_stock_current
    usd_exposure_pct = total_usd_assets / df_macro['current_val'].sum() if df_macro['current_val'].sum() > 0 else 0

    col_k1, col_k2, col_k3 = st.columns(3)
    col_k1.metric("Current Total Assets (TWD)", f"${total_macro_val:,.0f}", "Includes Stress Test")
    col_k2.metric("Defense / Offense Ratio", f"{def_ratio*100:.1f}% / {off_ratio*100:.1f}%", "Target: 70% / 30%")
    col_k3.metric("USD Asset Exposure", f"{usd_exposure_pct*100:.1f}%", "FX Sensitivity Zone")

    st.markdown("---")

    col_m_chart1, col_m_chart2 = st.columns([1.2, 1])
    with col_m_chart1:
        fig_macro_pie = px.pie(
            df_macro_stressed, values='current_val', names='asset_class',
            title="Asset Allocation Breakdown (Linked to Market & FX Sliders)",
            color='type', color_discrete_map={'Defense': '#4D96FF', 'Offense': '#FF6B6B'}, hole=0.4
        )
        fig_macro_pie.update_traces(textposition='inside', textinfo='percent+label')
        st.plotly_chart(fig_macro_pie, use_container_width=True)

    with col_m_chart2:
        st.markdown("**🛡️ Risk Defense & Rebalancing Rules:**")
        if off_ratio > 0.4:
            st.error("🚨 Alert: Offensive assets exceeded the 40% ceiling. Consider pausing equity additions.")
        elif off_ratio < 0.2:
            st.info("💡 Notice: Offensive allocation fell below the 20% floor. Consider accelerating DCA.")
        else:
            st.success("✅ Status Healthy: Defensive core remains anchored near 70%.")

        monthly_burn = 55555
        runway = cash_twd_total / monthly_burn if monthly_burn > 0 else 0
        st.markdown("---")
        st.info(f"""**⏳ Liquidity Runway Assessment:**
Total available flexible cash is **${cash_twd_total:,.0f} TWD**, supporting your US equity deployment plan for up to **{runway:.1f} months**.""")

# ==========================================
# 7. Micro Tab: Holdings Treemap & Table
# ==========================================
with tab_micro:
    if df_combined_micro.empty:
        st.info("👆 Upload 'TW Equities' or 'US Sub-brokerage' CSV statements above to parse holdings and P&L.")
    else:
        st.markdown("---")
        st.markdown("### 🗺️ Holdings Firepower Treemap")

        df_combined_micro['Unrealized P&L (TWD)'] = df_combined_micro['Market Value (TWD)'] - df_combined_micro['Cost Basis (TWD)']

        fig_tree = px.treemap(
            df_combined_micro,
            path=[px.Constant("All Securities"), 'Market', 'Security'],
            values='Market Value (TWD)',
            color='Return (%)',
            color_continuous_scale=px.colors.diverging.RdYlGn,
            color_continuous_midpoint=0,
            title="Area = Market Value (TWD) | Color = Unrealized Return (%)"
        )
        fig_tree.update_traces(textinfo="label+value+percent parent")
        st.plotly_chart(fig_tree, use_container_width=True)

        st.markdown("### 📋 Consolidated Brokerage Holdings")
        st.dataframe(
            df_combined_micro.style.format({
                'Market Value (TWD)': '{:,.0f}',
                'Cost Basis (TWD)': '{:,.0f}',
                'Unrealized P&L (TWD)': '{:,.0f}',
                'Return (%)': '{:+.2f}%'
            }),
            use_container_width=True
        )
