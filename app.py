"""Bull & Bear dashboard. Run: py -3.13 -m streamlit run app.py"""

import html
import re

import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from analysis.indicators import calculate_indicators
from debate_manager import analyze_stock

GREEN, RED, GOLD, BLUE, GREY = "#2fbf8f", "#f0645a", "#d7a94b", "#6ea8fe", "#8a95ab"
WINDOWS = {"1M": 21, "3M": 63, "6M": 126, "1Y": 252, "All": None}

# Popular NSE companies by industry, written as "Name:TICKER". This is only a
# shortcut list: any other symbol can be typed by hand. Tickers can change.
DIRECTORY = {
    "Banking": "HDFC Bank:HDFCBANK;ICICI Bank:ICICIBANK;State Bank of India:SBIN;Kotak Mahindra Bank:KOTAKBANK;Axis Bank:AXISBANK;IndusInd Bank:INDUSINDBK;Bank of Baroda:BANKBARODA;Punjab National Bank:PNB",
    "Financial services": "Bajaj Finance:BAJFINANCE;Bajaj Finserv:BAJAJFINSV;Life Insurance Corporation:LICI;SBI Life Insurance:SBILIFE;HDFC Life Insurance:HDFCLIFE;Shriram Finance:SHRIRAMFIN;Jio Financial Services:JIOFIN",
    "IT": "Tata Consultancy Services:TCS;Infosys:INFY;HCL Technologies:HCLTECH;Wipro:WIPRO;Tech Mahindra:TECHM;LTM (formerly LTIMindtree):LTM;Persistent Systems:PERSISTENT;Coforge:COFORGE;Mphasis:MPHASIS",
    "Automobile": "Maruti Suzuki:MARUTI;Mahindra & Mahindra:M&M;Tata Motors Passenger Vehicles:TMPV;Tata Motors Commercial Vehicles:TMCV;Bajaj Auto:BAJAJ-AUTO;Hero MotoCorp:HEROMOTOCO;Eicher Motors:EICHERMOT;TVS Motor:TVSMOTOR;Ashok Leyland:ASHOKLEY",
    "FMCG": "Hindustan Unilever:HINDUNILVR;ITC:ITC;Nestle India:NESTLEIND;Britannia:BRITANNIA;Tata Consumer Products:TATACONSUM;Dabur:DABUR;Godrej Consumer Products:GODREJCP;Marico:MARICO",
    "Pharma and healthcare": "Sun Pharma:SUNPHARMA;Dr. Reddy's:DRREDDY;Cipla:CIPLA;Divi's Laboratories:DIVISLAB;Lupin:LUPIN;Aurobindo Pharma:AUROPHARMA;Apollo Hospitals:APOLLOHOSP",
    "Energy and power": "Reliance Industries:RELIANCE;ONGC:ONGC;Indian Oil:IOC;Bharat Petroleum:BPCL;GAIL:GAIL;NTPC:NTPC;Power Grid:POWERGRID;Tata Power:TATAPOWER;Coal India:COALINDIA;Adani Green Energy:ADANIGREEN",
    "Infrastructure and materials": "Larsen & Toubro:LT;Adani Ports:ADANIPORTS;UltraTech Cement:ULTRACEMCO;Grasim:GRASIM;Ambuja Cements:AMBUJACEM;Tata Steel:TATASTEEL;JSW Steel:JSWSTEEL;Hindalco:HINDALCO;DLF:DLF",
    "Telecom, consumer and others": "Bharti Airtel:BHARTIARTL;Titan:TITAN;Asian Paints:ASIANPAINT;Trent:TRENT;Avenue Supermarts (DMart):DMART;Eternal (Zomato):ETERNAL;InterGlobe Aviation (IndiGo):INDIGO;Adani Enterprises:ADANIENT;Bharat Electronics:BEL;Hindustan Aeronautics:HAL",
}
COMPANIES = {}  # ticker -> label shown in the dropdown
for industry, entries in DIRECTORY.items():
    for entry in entries.split(";"):
        name, ticker = entry.split(":")
        COMPANIES[f"{ticker}.NS"] = f"{name} ({ticker}.NS) · {industry}"
PICK, TYPE = "Pick a popular company", "Type any ticker"

st.set_page_config(page_title="Bull & Bear", page_icon="⚖️", layout="wide")
st.markdown(f"""<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=IBM+Plex+Sans:wght@400;600&display=swap');
.stApp, .stApp p, .stApp li {{font-family:'IBM Plex Sans',sans-serif}}
h1, h2, h3, .serif {{font-family:'Fraunces',Georgia,serif !important}}
.card {{background:#141d30;border-radius:12px;padding:14px 18px;margin-bottom:12px;border-top:3px solid var(--c,#2a3652)}}
.card small {{color:{GREY}}} .card b {{display:block;font-size:1.45rem}}
.verdict {{text-align:center;padding:26px;border:2px solid var(--c);border-radius:16px;background:#141d30;margin:8px 0 18px}}
.verdict .serif {{font-size:2.6rem;color:var(--c)}}
</style>""", unsafe_allow_html=True)


def card(label, value, note="", color="#2a3652"):
    """Show one value. Text is escaped so outside data cannot inject HTML."""
    st.markdown(
        f'<div class="card" style="--c:{color}"><small>{html.escape(label)}</small>'
        f"<b>{html.escape(str(value))}</b><small>{html.escape(note) or '&nbsp;'}</small></div>",
        unsafe_allow_html=True,
    )


def fmt(value, pattern="{:,.2f}"):
    return "Not available" if value is None else pattern.format(value)


def ai_text(text):
    """Render AI Markdown. Escaping $ stops it being read as a maths formula."""
    st.markdown(text.replace("$", "\\$"))


def sections(text):
    """Split an agent reply into {heading: body} using its ### headings."""
    parts = re.split(r"^###\s+(.+)$", text or "", flags=re.MULTILINE)
    return {parts[i].strip(): parts[i + 1].strip() for i in range(1, len(parts) - 1, 2)}


def price_chart(data):
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.75, 0.25], vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=data.index, open=data.Open, high=data.High, low=data.Low,
                                 close=data.Close, name="Price",
                                 increasing_line_color=GREEN, decreasing_line_color=RED), 1, 1)
    for name, color in (("SMA 20", GOLD), ("SMA 50", BLUE), ("EMA 20", "#c58cf0")):
        fig.add_trace(go.Scatter(x=data.index, y=data[name], name=name, line=dict(color=color, width=1.4)), 1, 1)
    colors = [GREEN if c >= o else RED for o, c in zip(data.Open, data.Close)]
    fig.add_trace(go.Bar(x=data.index, y=data.Volume, name="Volume", marker_color=colors, opacity=0.6), 2, 1)
    return finish(fig, 540)


def momentum_chart(data):
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("RSI (14)", "MACD", "Returns (%)"))
    fig.add_trace(go.Scatter(x=data.index, y=data["RSI (14)"], name="RSI", line_color=GOLD), 1, 1)
    for level in (30, 70):
        fig.add_hline(y=level, line_dash="dot", line_color=GREY, row=1, col=1)
    fig.add_trace(go.Scatter(x=data.index, y=data["MACD"], name="MACD", line_color=BLUE), 2, 1)
    fig.add_trace(go.Scatter(x=data.index, y=data["MACD signal"], name="Signal", line_color=GOLD), 2, 1)
    for name, color in (("20-day return (%)", BLUE), ("1-day return (%)", GREY)):
        fig.add_trace(go.Scatter(x=data.index, y=data[name], name=name, line=dict(color=color, width=1)), 3, 1)
    return finish(fig, 620)


def finish(fig, height):
    fig.update_layout(template="plotly_dark", height=height, hovermode="x unified",
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      margin=dict(l=8, r=8, t=40, b=8), legend=dict(orientation="h", y=1.08),
                      xaxis_rangeslider_visible=False)
    fig.update_xaxes(rangebreaks=[dict(bounds=["sat", "mon"])])  # hide weekends
    return fig


def readings(ind, close):
    """Plain facts that explain the numbers. These are not predictions."""
    notes = []
    rsi = ind.get("RSI (14)")
    if rsi is not None:
        zone = "above 70, often called overbought" if rsi > 70 else "below 30, often called oversold" if rsi < 30 else "between 30 and 70"
        notes.append(f"RSI is {rsi}: {zone}.")
    for name in ("SMA 20", "SMA 50", "EMA 20"):
        if ind.get(name) is not None:
            side = "above" if close > ind[name] else "below" if close < ind[name] else "at"
            notes.append(f"The close is {side} the {name} ({ind[name]:,.2f}).")
    macd, signal = ind.get("MACD"), ind.get("MACD signal")
    if macd is not None and signal is not None:
        side = "above" if macd > signal else "below" if macd < signal else "level with"
        notes.append(f"MACD ({macd}) is {side} its signal line ({signal}).")
    volume = ind.get("Volume vs 20-day average")
    if volume is not None:
        notes.append(f"Volume is {volume} times its 20-day average.")
    return notes


# ---------- Search: the analysis runs only when this form is submitted ----------
st.title("⚖️ Bull & Bear")
st.caption("Two AI agents argue opposite sides of one stock from the same evidence. A third judges them.")
# Keep each input's value when its widget is hidden by switching modes.
for key, default in (("mode", PICK), ("picked", "RELIANCE.NS"), ("typed", "")):
    st.session_state[key] = st.session_state.get(key, default)

with st.container(border=True):
    mode = st.radio("How do you want to choose a stock?", [PICK, TYPE], key="mode", horizontal=True)
    c1, c2, c3 = st.columns([3, 1, 1], vertical_alignment="bottom")
    if mode == PICK:
        symbol = c1.selectbox(f"Search {len(COMPANIES)} companies by name, ticker or industry",
                              list(COMPANIES), format_func=COMPANIES.get, key="picked")
    else:
        symbol = c1.text_input("Stock symbol", key="typed", placeholder="e.g. IRCTC.NS or 500325.BO",
                               help="Indian stocks only: .NS for NSE, .BO for BSE. No suffix means NSE.").strip().upper()
    period = c2.selectbox("History", ["6mo", "1y", "2y", "5y", "10y"], index=3, key="period",
                          help="Longer periods give the ML model more examples.")
    run = c3.button("Analyze Stock", type="primary", width="stretch")
    st.caption(f"Symbol to analyse: **{symbol}**" if symbol else "Type a symbol to analyse.")

if run and not symbol:
    st.warning("Please type a stock symbol first.")
elif run:
    with st.spinner(f"Analysing {symbol}. This can take a few minutes."):
        try:
            st.session_state.result = analyze_stock(symbol, period)
        except Exception as error:  # last safety net
            st.session_state.pop("result", None)
            st.error(f"The analysis stopped unexpectedly: {error}")

result = st.session_state.get("result")
if not result:
    st.info("Pick a company or type a ticker, then press Analyze Stock.")
    st.stop()

for message in result["errors"]:
    st.error(message)
for message in result["warnings"]:
    st.warning(message)
if not result["success"]:
    st.stop()

# ---------- Header ----------
info, history, ind = result["stock_info"], result["history"], result["indicators"]
close = info["latest_close_inr"]
change = (history.Close.iloc[-1] / history.Close.iloc[-2] - 1) * 100 if len(history) > 1 else None
verdict = result["judge_verdict"]
color = {"BULL WINS": GREEN, "BEAR WINS": RED, "DRAW": GOLD}.get(verdict, GREY)

st.header(info.get("company_name") or result["symbol"])
st.caption(f"{result['symbol']} · {info.get('sector') or 'Sector not available'} · data to {info['latest_close_date']}")
ml = result["ml_prediction"]
a, b, c = st.columns(3)
with a:
    card("Latest close", f"₹{close:,.2f}", fmt(change, "{:+.2f}% on the day"),
         GREY if change is None else GREEN if change >= 0 else RED)
with b:
    card("ML classification", ml["condition"] if ml else "Not available", "Next 5 trading days",
         {"BULLISH": GREEN, "BEARISH": RED}.get(ml["condition"] if ml else "", GREY))
    st.caption("**A model’s forecast.** Random Forest tree votes classify the "
               "next five trading days. It can be wrong.")
with c:
    note = "Judged by AI" if result["judged_by_ai"] else "Not judged by AI"
    card("Judge verdict", verdict or "No verdict", note, color)
    st.caption("**A debate ruling.** It rates which argument is better supported "
               "by the evidence, not where the price will go.")
st.info(
    "**These two can disagree, and that is not an error.**\n\n"
    "- ML **BULLISH** does not automatically mean the Bull Agent wins.\n"
    "- ML **BEARISH** does not automatically mean the Bear Agent wins.\n"
    "- The Judge sees the ML result as one piece of evidence, but weighs the "
    "arguments for itself.",
    icon="⚖️",
)

debate_tab, market_tab, ml_tab, company_tab = st.tabs(["The debate", "Charts", "ML model", "Company"])

with debate_tab:
    judge = sections(result["judge_explanation"])
    st.markdown(f'<div class="verdict" style="--c:{color}"><div class="serif">{html.escape(verdict or "No verdict")}</div></div>',
                unsafe_allow_html=True)
    if judge:
        ai_text(judge.get("Explanation", ""))
    else:
        st.write("The Judge did not produce a written ruling. See the messages at the top.")
    for column, side, emoji, tint in zip(st.columns(2), ("bull", "bear"), ("🐂", "🐻"), (GREEN, RED)):
        with column:
            st.markdown(f"<h3 style='color:{tint}'>{emoji} {side.title()} case</h3>", unsafe_allow_html=True)
            reply = result[f"{side}_response"]
            with st.container(border=True):
                if not reply:
                    st.write("No reply from this agent.")
                    continue
                parts = sections(reply)
                if not parts:
                    ai_text(reply)
                for i, (title, body) in enumerate(parts.items()):
                    with st.expander(title, expanded=i < 2):
                        ai_text(body)
    if judge:
        st.subheader("The Judge’s notes")
        for title, body in judge.items():
            if title not in ("Verdict", "Explanation"):
                with st.expander(title, expanded=title.startswith("Strongest")):
                    ai_text(body)

with market_tab:
    window = st.radio("Chart window", list(WINDOWS), index=2, horizontal=True)
    data = calculate_indicators(history)  # local maths only, no API calls
    if WINDOWS[window]:
        data = data.tail(WINDOWS[window])  # slice after calculating
    st.plotly_chart(price_chart(data), width="stretch")
    st.plotly_chart(momentum_chart(data), width="stretch")
    columns = st.columns(3)
    for i, (name, value) in enumerate(ind.items()):
        with columns[i % 3]:
            card(name, fmt(value))
    st.markdown("\n".join(f"- {note}" for note in readings(ind, close)) or "Not enough data for readings.")

with ml_tab:
    metrics = result["ml_metrics"]
    if not ml or not metrics:
        st.info("No ML result for this run. The warning at the top explains why.")
    else:
        st.write("Share of Random Forest tree votes. These are not real-world odds.")
        votes = ml["probabilities"]
        fig = go.Figure(go.Bar(x=list(votes.values()), y=list(votes), orientation="h",
                               marker_color=[{"BULLISH": GREEN, "BEARISH": RED}.get(k, GOLD) for k in votes],
                               text=[f"{v:.0%}" for v in votes.values()]))
        fig.update_layout(template="plotly_dark", height=220, margin=dict(l=8, r=8, t=8, b=8),
                          paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                          xaxis=dict(tickformat=".0%", range=[0, 1]))
        st.plotly_chart(fig, width="stretch")
        if metrics["accuracy"] <= metrics["baseline_accuracy"]:
            st.warning("On unseen data this model did no better than always guessing one class. Treat it as weak evidence.")
        names = {"accuracy": "Accuracy", "baseline_accuracy": "Baseline", "precision": "Precision",
                 "recall": "Recall", "f1_score": "F1-score"}
        for column, (key, label) in zip(st.columns(5), names.items()):
            column.metric(label, f"{metrics[key]:.1%}")
        st.caption(f"Trained on {metrics['train_samples']} older days, tested on {metrics['test_samples']} newer days. "
                   "Precision, recall and F1 are averages over the three classes.")
        st.dataframe(metrics["confusion_matrix"], width="stretch")

with company_tab:
    left, right = st.columns(2)
    cap = info.get("market_cap")
    with left:
        card("Industry", info.get("industry") or "Not available")
        card("Market capitalisation", "Not available" if cap is None else f"₹{cap / 1e7:,.0f} crore")
        card("P/E ratio", fmt(info.get("pe_ratio")))
    with right:
        card("52-week high", fmt(info.get("week_52_high"), "₹{:,.2f}"))
        card("52-week low", fmt(info.get("week_52_low"), "₹{:,.2f}"))
    st.dataframe(history.sort_index(ascending=False).round(2), width="stretch", height=300)

report = "\n\n".join([
    f"# Bull & Bear: {result['symbol']} ({info['latest_close_date']})",
    f"Verdict: {verdict or 'No verdict'}",
    "## Bull\n" + (result["bull_response"] or "Not available"),
    "## Bear\n" + (result["bear_response"] or "Not available"),
    "## Judge\n" + (result["judge_explanation"] or "Not available"),
    "Educational analysis only, not investment advice.",
])
st.download_button("Download the debate", report, f"{result['symbol']}_debate.md")
st.divider()
st.caption("Educational project, not investment advice. AI agents and the ML model can be wrong. Yahoo Finance data may be delayed or incomplete.")