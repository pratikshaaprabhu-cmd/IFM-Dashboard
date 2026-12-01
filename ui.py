"""Presentation layer: theme CSS and small HTML builders. No financial logic lives here.

Visual language: warm dark glass cards with orange/mint accents (reference 1) combined with
thin-line HUD panels, corner brackets and monospace readouts (reference 2)."""
from html import escape

import pandas as pd
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root{--bg:#0C0806;--line:rgba(255,255,255,.08);--line2:rgba(255,236,222,.16);--text:#F5EEE8;--muted:#A89A8E;--dim:#7A6D64;
--orange:#FF7A1A;--orange2:#FFA04A;--mint:#3DDC97;--red:#FF6B6B;--cream:#F2E6DA;
--mono:'JetBrains Mono',ui-monospace,Consolas,monospace;--sans:'Manrope',system-ui,-apple-system,'Segoe UI',sans-serif;
--glass:linear-gradient(160deg,rgba(255,236,222,.075),rgba(255,236,222,.02));}
.stApp{background:radial-gradient(1000px 620px at 94% -12%,rgba(255,122,26,.24),transparent 60%),
 radial-gradient(820px 540px at 4% 112%,rgba(255,110,20,.15),transparent 62%),
 radial-gradient(900px 700px at 55% 45%,rgba(90,45,20,.20),transparent 70%),var(--bg);background-attachment:fixed;color:var(--text)}
.stApp,.stApp p,.stApp li,.stApp label,.stApp input,.stApp button,.stApp summary{font-family:var(--sans)}
.stApp code{font-family:var(--mono);background:rgba(255,255,255,.06);color:var(--orange2)}
[data-testid="stHeader"]{background:transparent}
[data-testid="stMainBlockContainer"],.block-container{padding:1.4rem 2.2rem 2.5rem;max-width:1520px}
[data-testid="stCaptionContainer"],[data-testid="stCaptionContainer"] p{color:var(--muted);font-size:12.5px}
hr{border-color:var(--line)}

/* ---------- icon rail (sidebar) ---------- */
section[data-testid="stSidebar"]{width:104px!important;min-width:104px!important;max-width:104px!important;
 background:linear-gradient(180deg,rgba(30,20,15,.95),rgba(14,10,8,.95));border-right:1px solid var(--line)}
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{padding:.6rem .5rem 0;height:auto;min-height:2rem}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding:0 .55rem 1.5rem}
.brand{width:48px;height:48px;margin:0 auto 1.4rem;border-radius:15px;display:grid;place-items:center;
 font:800 17px/1 var(--sans);color:#120a05;background:linear-gradient(150deg,#FFC07A,var(--orange) 55%,#C2410C);
 box-shadow:0 10px 30px rgba(255,122,26,.35)}
section[data-testid="stSidebar"] [role="radiogroup"]{gap:.3rem;width:100%}
section[data-testid="stSidebar"] [role="radiogroup"]>div{width:100%}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]{margin:0;padding:.4rem 0;width:100%;justify-content:center;border-radius:14px;cursor:pointer;transition:background .2s}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]:hover{background:rgba(255,255,255,.04)}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]>div{width:100%;justify-content:center}
section[data-testid="stSidebar"] [data-testid="stRadioOption"]>div>div:first-child{display:none}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] p{display:flex;flex-direction:column;align-items:center;gap:6px;margin:0;
 font-size:10.5px;font-weight:600;letter-spacing:.02em;color:var(--muted);text-align:center;white-space:nowrap}
section[data-testid="stSidebar"] [data-testid="stRadioOption"] span[role="img"]{font-size:21px;width:44px;height:44px;display:grid!important;place-items:center;
 border-radius:13px;background:rgba(255,255,255,.035);border:1px solid var(--line);color:var(--muted);transition:all .2s}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] span[role="img"]{color:#fff;border-color:transparent;
 background:linear-gradient(150deg,var(--orange2),var(--orange));box-shadow:0 8px 24px rgba(255,122,26,.45)}
section[data-testid="stSidebar"] [data-testid="stRadioOption"][data-selected="true"] p{color:var(--text)}

/* ---------- page header + strips ---------- */
.eyebrow{font:500 11px/1.4 var(--mono);letter-spacing:.14em;text-transform:uppercase;color:var(--dim)}
.page-title{font:700 30px/1.15 var(--sans);letter-spacing:-.02em;color:var(--text);margin:.25rem 0 0}
.page-title .jp{font:400 14px/1 var(--mono);color:var(--orange2);margin-left:.8rem;letter-spacing:.08em;vertical-align:middle}
.strip{display:flex;flex-wrap:wrap;gap:.6rem 1.2rem;align-items:center;justify-content:space-between;margin:.6rem 0 1.1rem;padding:.55rem .9rem;
 border:1px solid var(--line2);border-radius:16px;background:rgba(255,236,222,.035);font:500 11.5px/1.4 var(--mono);color:var(--muted)}
.strip b{color:var(--cream);font-weight:500}
.pill{display:inline-flex;align-items:center;gap:.45rem;padding:.2rem .65rem;border-radius:999px;background:rgba(255,255,255,.05);border:1px solid var(--line);white-space:nowrap}
.dot{width:7px;height:7px;border-radius:50%;background:var(--mint);box-shadow:0 0 10px var(--mint)}
.footer{margin-top:2rem;padding:.7rem 0;border-top:1px solid var(--line2);display:flex;flex-wrap:wrap;gap:.5rem 1.4rem;
 font:500 10.5px/1.5 var(--mono);letter-spacing:.06em;color:var(--dim)}
.footer i{display:inline-block;width:8px;height:8px;margin-right:.4rem;background:var(--orange)}

/* ---------- glass cards ---------- */
[class*="st-key-card_"],.kpi{background:var(--glass);border:1px solid var(--line);border-radius:24px;
 box-shadow:0 22px 50px rgba(0,0,0,.35),inset 0 1px 0 rgba(255,255,255,.05);backdrop-filter:blur(18px);-webkit-backdrop-filter:blur(18px)}
[class*="st-key-card_"]{padding:20px 22px 14px}
.kpi{padding:18px 20px;min-height:124px;margin-bottom:1rem}
[class*="st-key-card_tolerance"],[class*="st-key-card_notional"]{min-height:124px;justify-content:center}
.kpi-label{font-size:13px;font-weight:500;color:var(--muted);display:flex;gap:.5rem;align-items:center;justify-content:space-between}
.kpi-value{font:700 27px/1.1 var(--sans);letter-spacing:-.02em;color:var(--text);margin-top:10px;display:flex;align-items:center;gap:10px;flex-wrap:wrap}
.kpi-value.up{color:var(--mint)} .kpi-value.down{color:var(--red)}
.kpi-sub{font:400 11px/1.5 var(--mono);color:var(--dim);margin-top:8px}
.tag{font:600 9.5px/1 var(--mono);letter-spacing:.1em;text-transform:uppercase;padding:4px 7px;border-radius:6px;border:1px solid var(--line2);color:var(--cream)}
.tag.theory{border-style:dashed;color:var(--orange2);border-color:rgba(255,160,74,.45)}
.chip{font:600 12px/1 var(--sans);padding:5px 9px;border-radius:999px;color:var(--mint);background:rgba(61,220,151,.13);white-space:nowrap}
.chip.down{color:var(--red);background:rgba(255,107,107,.13)}
.sec{margin-bottom:.4rem}
.sec-title{font:700 16px/1.3 var(--sans);color:var(--text)}
.sec-sub{font:400 11px/1.5 var(--mono);color:var(--dim);margin-top:2px}
.hero-label{font-size:15px;font-weight:600;color:var(--cream)}
.hero-value{font:700 34px/1.1 var(--sans);letter-spacing:-.02em;margin:.35rem 0 .2rem;display:flex;gap:12px;align-items:center;flex-wrap:wrap}

/* orange promo card */
[class*="st-key-card_promo"]{position:relative;overflow:hidden;border:none;
 background:radial-gradient(circle at 92% 88%,rgba(255,214,170,.38),transparent 42%),linear-gradient(150deg,#FFA04A 0%,#F2690F 46%,#8E3407 100%)}
[class*="st-key-card_promo"]::after{content:"¥";position:absolute;right:-6px;bottom:-62px;font:800 210px/1 var(--sans);color:rgba(30,10,0,.22);pointer-events:none}
.promo-eyebrow{font:600 11px/1.4 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:rgba(255,245,235,.85)}
.promo-value{font:800 40px/1.05 var(--sans);letter-spacing:-.03em;color:#fff;margin:.5rem 0 .3rem}
.promo-text{font-size:15px;font-weight:600;color:#fff;max-width:260px}
.promo-sub{font:400 11px/1.5 var(--mono);color:rgba(255,240,228,.82);margin:.5rem 0 .2rem;max-width:280px}
[class*="st-key-card_promo"] .stButton button{background:#fff;color:#1A1410;border:none;border-radius:14px;font-weight:700;position:relative;z-index:1}
[class*="st-key-card_promo"] .stButton button:hover{background:#FFF1E6;color:#1A1410}
[class*="st-key-card_promo"] button p{color:#1A1410}

/* stacked rate cards */
.stack{position:relative;padding-top:74px;margin:.6rem 0 1rem}
.rc{border-radius:18px;padding:12px 16px;display:flex;justify-content:space-between;align-items:center;font:500 12px/1.3 var(--mono)}
.rc b{font:700 14px/1 var(--sans);color:var(--text)}
.rc-b2,.rc-b1{position:absolute;left:0;right:0;height:62px;align-items:flex-start;color:var(--muted)}
.rc-b2{top:0;margin:0 22px;background:rgba(255,236,222,.06);border:1px solid var(--line)}
.rc-b1{top:32px;margin:0 11px;background:rgba(255,236,222,.10);border:1px solid var(--line)}
.rc-front{position:relative;display:block;padding:18px 18px 16px;min-height:150px;
 background:radial-gradient(circle at 100% 0,rgba(255,122,26,.22),transparent 55%),linear-gradient(160deg,#2A1E18,#15100D);border:1px solid var(--line2);box-shadow:0 18px 40px rgba(0,0,0,.45)}
.rc-top{display:flex;justify-content:space-between;align-items:center;font:700 13px/1 var(--mono);letter-spacing:.12em;color:var(--cream)}
.emv{width:34px;height:26px;border-radius:6px;background:linear-gradient(135deg,#d9d2cb,#8f8780);position:relative}
.emv::after{content:"";position:absolute;inset:6px 9px;border:1px solid rgba(0,0,0,.35);border-radius:3px}
.rc-label{font:500 12.5px/1 var(--sans);color:var(--muted);margin-top:22px}
.rc-value{font:700 30px/1.1 var(--sans);letter-spacing:-.02em;color:var(--text);margin-top:6px;display:flex;gap:10px;align-items:center}

/* observation list (transactions style) */
.tx{display:flex;align-items:center;gap:12px;padding:10px 12px;margin-bottom:8px;border-radius:16px;background:rgba(255,236,222,.04);border:1px solid var(--line)}
.tx-ic{flex:0 0 40px;height:40px;border-radius:12px;display:grid;place-items:center;font:600 10.5px/1 var(--mono);color:var(--cream);
 background:linear-gradient(160deg,rgba(255,255,255,.10),rgba(255,255,255,.03));border:1px solid var(--line)}
.tx-main{flex:1;min-width:0}
.tx-name{font:600 13.5px/1.3 var(--sans);color:var(--text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.tx-date{font:400 10.5px/1.4 var(--mono);color:var(--dim)}
.tx-val{font:600 13.5px/1 var(--mono);color:var(--cream);white-space:nowrap}
.tx-val.up{color:var(--mint)} .tx-val.down{color:var(--red)}

/* ---------- HUD panels ---------- */
[class*="st-key-hud_"]{position:relative;padding:16px 18px 12px;border:1px solid var(--line2);border-radius:4px;
 background:repeating-linear-gradient(0deg,rgba(255,255,255,.018) 0 1px,transparent 1px 4px),linear-gradient(180deg,rgba(10,7,6,.78),rgba(10,7,6,.6))}
[class*="st-key-hud_"]::before{content:"";position:absolute;inset:-1px;pointer-events:none;--c:rgba(245,238,232,.85);background:
 linear-gradient(var(--c),var(--c)) left top/16px 2px no-repeat,linear-gradient(var(--c),var(--c)) left top/2px 16px no-repeat,
 linear-gradient(var(--c),var(--c)) right top/16px 2px no-repeat,linear-gradient(var(--c),var(--c)) right top/2px 16px no-repeat,
 linear-gradient(var(--c),var(--c)) left bottom/16px 2px no-repeat,linear-gradient(var(--c),var(--c)) left bottom/2px 16px no-repeat,
 linear-gradient(var(--c),var(--c)) right bottom/16px 2px no-repeat,linear-gradient(var(--c),var(--c)) right bottom/2px 16px no-repeat}
.hud-title{display:flex;align-items:center;gap:.6rem;font:600 12px/1.3 var(--mono);letter-spacing:.12em;text-transform:uppercase;color:var(--cream);
 padding-bottom:.55rem;margin-bottom:.6rem;border-bottom:1px solid var(--line2)}
.hud-title i{width:8px;height:8px;background:var(--orange);box-shadow:0 0 10px var(--orange)}
.hud-title span{margin-left:auto;color:var(--dim);letter-spacing:.08em;text-transform:none;font-weight:400}
.readouts{display:grid;grid-template-columns:1fr 1.5fr .7fr;gap:8px;margin-top:.4rem}
.ro{border-left:2px solid var(--orange);padding:2px 10px;min-width:0}
.ro div{font:400 10px/1.4 var(--mono);letter-spacing:.06em;text-transform:uppercase;color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ro b{font:600 16px/1.4 var(--mono);color:var(--text);white-space:nowrap}
.note{display:flex;gap:12px;padding:10px 0;border-bottom:1px dashed var(--line2);font-size:14px;line-height:1.6;color:var(--cream)}
.note:last-child{border-bottom:none}
.note em{font:600 11px/1.9 var(--mono);font-style:normal;color:var(--orange2)}
.hud-table{width:100%;border-collapse:collapse;font:400 12.5px/1.5 var(--mono)}
.hud-table th{text-align:left;font-weight:500;font-size:10.5px;letter-spacing:.1em;text-transform:uppercase;color:var(--dim);padding:6px 10px;border-bottom:1px solid var(--line2)}
.hud-table td{padding:8px 10px;border-bottom:1px solid var(--line);color:var(--cream)}
.hud-table td:first-child{color:var(--orange2)}

/* ---------- native widgets ---------- */
.stButton button,.stDownloadButton button{border-radius:14px;font-weight:600;border:1px solid var(--line2);background:rgba(255,236,222,.06);color:var(--text);min-height:44px}
.stButton button:hover,.stDownloadButton button:hover{border-color:var(--orange);color:var(--text);background:rgba(255,122,26,.10)}
.stButton button[kind="primary"]{background:linear-gradient(150deg,var(--orange2),var(--orange));border:none;color:#fff;box-shadow:0 10px 26px rgba(255,122,26,.35)}
.stButton button[kind="primary"]:hover{filter:brightness(1.08);color:#fff}
[data-testid="stExpander"] details{border:1px solid var(--line2);border-radius:4px;background:rgba(10,7,6,.55)}
[data-testid="stExpander"] summary p{font:600 12px/1.3 var(--mono);letter-spacing:.1em;text-transform:uppercase;color:var(--cream)}
[data-testid="stAlert"]>div,[data-testid="stAlertContainer"]{border-radius:16px}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:10px;overflow:hidden}
[data-testid="stNumberInput"] input,[data-baseweb="input"]{border-radius:12px}
[data-testid="stSlider"] label p,[data-testid="stNumberInput"] label p{font:500 12px/1.4 var(--mono);color:var(--muted)}
[data-testid="stPlotlyChart"]{margin-top:-.2rem}

/* medium widths: split_* columns stack full-width, grid_* columns go two per row, hero header stacks */
@media (max-width: 1180px){
 [class*="st-key-split_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]{flex-wrap:wrap}
 [class*="st-key-split_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:100%!important}
}
@media (max-width: 1000px){
 [class*="st-key-grid_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]{flex-wrap:wrap}
 [class*="st-key-grid_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 calc(50% - 1rem)!important;min-width:calc(50% - 1rem)!important}
}
@media (max-width: 640px){
 [class*="st-key-grid_"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important;min-width:100%!important}
}
@media (max-width: 900px){
 [class*="st-key-card_hero"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]{flex-wrap:wrap}
 [class*="st-key-card_hero"]>[data-testid="stLayoutWrapper"]>[data-testid="stHorizontalBlock"]>[data-testid="stColumn"]{flex:1 1 100%!important;width:100%!important;min-width:100%!important}
}
@media (max-width: 760px){
 [data-testid="stMainBlockContainer"],.block-container{padding:3.4rem 1rem 2rem}
 .page-title{font-size:24px}.page-title .jp{display:block;margin:.4rem 0 0}
 .pill{white-space:normal}.pill b{overflow-wrap:anywhere}
 .hero-value{font-size:28px}.readouts{grid-template-columns:1fr 1fr}
}
"""

BRAND = '<div class="brand" title="USD/JPY International Financial Management">¥$</div>'


def inject():
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def html(markup):
    st.markdown(markup, unsafe_allow_html=True)


def card(key):
    """Glass card (reference 1). Styled through the st-key-card_* class Streamlit adds."""
    return st.container(key=f"card_{key}")


def hud(key):
    """Thin-line HUD panel with corner brackets (reference 2)."""
    return st.container(key=f"hud_{key}")


def split(key, spec, gap="medium", **kw):
    """Side-by-side columns that stack full-width on medium screens (<=1180px)."""
    return st.container(key=f"split_{key}").columns(spec, gap=gap, **kw)


def grid(key, n, gap="small"):
    """A row of n tiles that wraps to two per row on medium screens (<=1000px)."""
    return st.container(key=f"grid_{key}").columns(n, gap=gap)


def sign(v):
    if v is None or pd.isna(v) or v == 0:
        return ""
    return "up" if v > 0 else "down"


def chip(text, tone=""):
    arrow = {"up": "↑ ", "down": "↓ "}.get(tone, "")
    return f'<span class="chip {tone}">{arrow}{escape(text)}</span>'


def tag(kind):
    """'Actual' for observed market data, 'Theoretical' for model benchmarks (never forecasts)."""
    return f'<span class="tag{" theory" if kind == "Theoretical" else ""}">{kind}</span>'


def kpi(label, value, sub="", kind="", tone="", chip_html=""):
    html(f'<div class="kpi"><div class="kpi-label">{escape(label)}{tag(kind) if kind else ""}</div>'
         f'<div class="kpi-value {tone}">{escape(str(value))}{chip_html}</div>'
         f'<div class="kpi-sub">{escape(sub)}</div></div>')


def page_header(title, jp):
    html(f'<div class="eyebrow">USD/JPY · International Financial Management</div>'
         f'<div class="page-title" role="heading" aria-level="1">{escape(title)}<span class="jp">{jp}</span></div>')


def strip(disclaimer, source):
    html(f'<div class="strip"><span>{escape(disclaimer)}</span>'
         f'<span class="pill"><span class="dot"></span><b>{escape(source)}</b></span></div>')


def section(title, sub=""):
    sub_html = f'<div class="sec-sub">{escape(sub)}</div>' if sub else ""
    html(f'<div class="sec"><div class="sec-title">{escape(title)}</div>{sub_html}</div>')


def hud_title(text, jp=""):
    html(f'<div class="hud-title"><i></i>{escape(text)}<span>{jp}</span></div>')


def notes(lines):
    html("".join(f'<div class="note"><em>{i:02d}</em><div>{escape(t)}</div></div>' for i, t in enumerate(lines, 1)))


def footer(items):
    html('<div class="footer">' + "".join(f"<span><i></i>{escape(t)}</span>" for t in items) + "</div>")
