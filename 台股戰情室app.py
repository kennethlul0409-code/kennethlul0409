
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(layout="wide", page_title="台股 AI 戰情室 (Pro)", page_icon="🚀")

# CSS 優化
st.markdown("""
    <style>
    .metric-card { background-color: #f0f2f6; padding: 15px; border-radius: 10px; border-left: 5px solid #ff4b4b; }
    </style>
""", unsafe_allow_html=True)

st.title("🚀 台股 AI 戰情室 (Pro)")
st.info("功能全開：包含熱度排行、RSI 指標偵測、爆發股篩選")

# 核心數據函數
@st.cache_data(ttl=600)
def get_batch_data(ticker_list):
    data_map = {}
    # 顯示進度
    my_bar = st.progress(0, text="AI 正在連線交易所抓取數據...")
    
    for i, ticker in enumerate(ticker_list):
        try:
            full_ticker = ticker if ticker.endswith('.TW') else f"{ticker}.TW"
            df = yf.download(full_ticker, period="3mo", progress=False)
            if not df.empty and len(df) > 20:
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)
                
                # 指標計算
                df['MA5'] = df['Close'].rolling(window=5).mean()
                df['MA20'] = df['Close'].rolling(window=20).mean()
                df['Vol_MA5'] = df['Volume'].rolling(window=5).mean()
                
                # RSI
                delta = df['Close'].diff()
                gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
                loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
                rs = gain / loss
                df['RSI'] = 100 - (100 / (1 + rs))
                
                data_map[full_ticker] = df
        except:
            pass
        my_bar.progress((i + 1) / len(ticker_list))
    
    my_bar.empty()
    return data_map

# 側邊欄
with st.sidebar:
    st.header("監控設定")
    default = ["2330", "2317", "2454", "2603", "2609", "2382", "3231", "3035", "3008", "2303"]
    user_input = st.text_area("輸入代碼 (逗號分隔)", value=",".join(default))
    tickers = [x.strip() for x in user_input.split(',')]

# 執行抓取
data_map = get_batch_data(tickers)

if not data_map:
    st.error("無法取得數據，請檢查代碼。")
    st.stop()

# 分頁顯示
tab1, tab2, tab3 = st.tabs(["🔥 爆發股快篩", "🏆 熱度排行", "📊 深度圖表"])

with tab1:
    st.subheader("🤖 AI 訊號：隱藏爆發股")
    st.markdown("篩選：`量增 (>1.5倍)` + `站上月線`")
    gems = []
    for t, df in data_map.items():
        curr = df.iloc[-1]
        # 簡單防錯
        if pd.isna(curr['MA20']) or pd.isna(curr['Vol_MA5']): continue
        
        if (curr['Volume'] > curr['Vol_MA5']*1.5) and (curr['Close'] > curr['MA20']):
            gems.append({
                "代碼": t.replace('.TW',''),
                "現價": f"{curr['Close']:.2f}",
                "RSI": f"{curr['RSI']:.1f}",
                "爆量倍數": f"{(curr['Volume']/curr['Vol_MA5']):.1f}x"
            })
    if gems:
        st.dataframe(pd.DataFrame(gems), use_container_width=True)
    else:
        st.info("今日無符合「強力爆發」訊號的股票。")

with tab2:
    st.subheader("📈 漲跌幅排行")
    ranks = []
    for t, df in data_map.items():
        curr = df.iloc[-1]
        prev = df.iloc[-2]
        chg = (curr['Close'] - prev['Close']) / prev['Close'] * 100
        ranks.append({"代碼": t.replace('.TW',''), "漲跌幅%": round(chg,2), "成交量": int(curr['Volume']/1000)})
    
    st.dataframe(pd.DataFrame(ranks).sort_values("漲跌幅%", ascending=False).style.background_gradient(subset=['漲跌幅%'], cmap='RdYlGn'), use_container_width=True)

with tab3:
    target = st.selectbox("選擇股票", list(data_map.keys()))
    if target:
        df = data_map[target]
        fig = go.Figure()
        fig.add_trace(go.Candlestick(x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'], name='K線'))
        fig.add_trace(go.Scatter(x=df.index, y=df['MA5'], line=dict(color='orange'), name='MA5'))
        fig.add_trace(go.Scatter(x=df.index, y=df['MA20'], line=dict(color='purple'), name='MA20'))
        st.plotly_chart(fig, use_container_width=True)
