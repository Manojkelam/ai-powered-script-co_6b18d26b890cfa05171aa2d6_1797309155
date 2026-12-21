"""Streamlit UI - Liquid Glass design: streamlit run app.py"""
import html
import json

import streamlit as st

import config
from data_loader import character_index, load_scenes
from engine import EngineError, create_engine

st.set_page_config(
    page_title="Script Consistency Checker AI",
    page_icon="🎬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ====================================================================== LIQUID GLASS CSS
CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800;900&display=swap');

/* ---------- base + animated aurora background ---------- */
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp { background: #070714; }
.stApp::before {
  content: ""; position: fixed; inset: -25%; z-index: 0; pointer-events: none;
  background:
    radial-gradient(38% 38% at 18% 22%, rgba(124,58,237,.60), transparent 70%),
    radial-gradient(34% 34% at 82% 18%, rgba(236,72,153,.48), transparent 70%),
    radial-gradient(40% 40% at 72% 85%, rgba(56,189,248,.40), transparent 70%),
    radial-gradient(30% 30% at 14% 82%, rgba(249,115,22,.34), transparent 70%);
  filter: blur(48px); animation: drift 24s ease-in-out infinite alternate;
}
@keyframes drift { from { transform: translate3d(-3%,-2%,0) scale(1); } to { transform: translate3d(4%,3%,0) scale(1.12); } }
@keyframes rise { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: translateY(0); } }
@keyframes pulse { 0%,100% { box-shadow: 0 0 0 0 rgba(74,222,128,.6); } 50% { box-shadow: 0 0 0 7px rgba(74,222,128,0); } }

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }
.block-container { position: relative; z-index: 1; padding-top: 1.4rem; max-width: 1180px; }

.stApp, .stApp p, .stApp li, .stApp label, .stApp h1, .stApp h2, .stApp h3, .stApp h4,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] { color: #eef2ff; }
.stApp [data-testid="stCaptionContainer"] { color: rgba(226,232,255,.65); }
.stApp code { background: rgba(255,255,255,.12); color: #fbcfe8; border-radius: 6px; }
.stApp hr { border-color: rgba(255,255,255,.12); }

/* ---------- the glass material ---------- */
.glass {
  position: relative; overflow: hidden; border-radius: 26px;
  background: linear-gradient(135deg, rgba(255,255,255,.17), rgba(255,255,255,.05));
  backdrop-filter: blur(24px) saturate(190%); -webkit-backdrop-filter: blur(24px) saturate(190%);
  border: 1px solid rgba(255,255,255,.22);
  box-shadow: 0 10px 36px rgba(0,0,0,.38), inset 0 1px 0 rgba(255,255,255,.5), inset 0 -1px 0 rgba(255,255,255,.08);
  animation: rise .6s cubic-bezier(.2,.8,.2,1) both;
  transition: transform .35s cubic-bezier(.2,.8,.2,1), box-shadow .35s, border-color .35s;
}
.glass::before {            /* specular highlight */
  content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none;
  background: linear-gradient(118deg, rgba(255,255,255,.30) 0%, rgba(255,255,255,.04) 34%, transparent 55%);
}
.glass:hover { transform: translateY(-4px); border-color: rgba(255,255,255,.38);
  box-shadow: 0 18px 50px rgba(0,0,0,.5), inset 0 1px 0 rgba(255,255,255,.6), inset 0 -1px 0 rgba(255,255,255,.1); }

/* ---------- hero ---------- */
.hero { padding: 2.3rem 2.5rem; margin-bottom: 1.2rem; }
.hero-title { font-size: 2.6rem; font-weight: 900; letter-spacing: -.03em; line-height: 1.1;
  background: linear-gradient(90deg,#ffffff 0%,#f5d0fe 45%,#bae6fd 100%);
  -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent; }
.hero-sub { margin: .6rem 0 1.2rem; font-size: 1.08rem; color: rgba(238,242,255,.82); max-width: 640px; }
.pill { display: inline-flex; align-items: center; gap: .4rem; padding: .28rem .8rem; margin: 0 .45rem .45rem 0;
  border-radius: 999px; font-size: .78rem; font-weight: 600; color: #fff;
  background: rgba(255,255,255,.12); border: 1px solid rgba(255,255,255,.28);
  backdrop-filter: blur(10px); box-shadow: inset 0 1px 0 rgba(255,255,255,.35); }
.dot { width: 8px; height: 8px; border-radius: 50%; background: #4ade80; animation: pulse 2s infinite; }

/* ---------- stat tiles ---------- */
.stats { display: grid; grid-template-columns: repeat(4,1fr); gap: 1rem; margin: 0 0 1.5rem; }
.stats3 { grid-template-columns: repeat(3,1fr); }
.stat { padding: 1.1rem 1.3rem; border-radius: 22px; }
.stat .ic { font-size: 1.25rem; }
.stat .n { font-size: 2rem; font-weight: 900; line-height: 1.15; letter-spacing: -.02em;
  background: linear-gradient(135deg,#fff,var(--accent)); -webkit-background-clip: text; background-clip: text;
  -webkit-text-fill-color: transparent; }
.stat .l { font-size: .72rem; text-transform: uppercase; letter-spacing: .09em; color: rgba(226,232,255,.7); font-weight: 600; }

/* ---------- contradiction cards ---------- */
.card { padding: 1.3rem 1.5rem; margin-bottom: 1.1rem;
  background: linear-gradient(135deg, rgba(var(--rgb),.22), rgba(255,255,255,.05) 60%);
  border-color: rgba(var(--rgb),.5);
  box-shadow: 0 10px 36px rgba(0,0,0,.38), 0 0 34px rgba(var(--rgb),.22), inset 0 1px 0 rgba(255,255,255,.5); }
.card-head { display: flex; justify-content: space-between; align-items: center; gap: .6rem; flex-wrap: wrap; position: relative; }
.card-title { font-weight: 800; font-size: 1.1rem; }
.sev { display: inline-flex; align-items: center; gap: .45rem; font-weight: 800; font-size: .72rem; letter-spacing: .1em;
  padding: .3rem .85rem; border-radius: 999px; color: #fff;
  background: rgba(var(--rgb),.55); border: 1px solid rgba(var(--rgb),.9); box-shadow: 0 0 16px rgba(var(--rgb),.5); }
.card-body { margin: .8rem 0 .9rem; line-height: 1.65; position: relative; color: #f1f5ff; }
.label { font-size: .72rem; text-transform: uppercase; letter-spacing: .09em; color: rgba(226,232,255,.65); font-weight: 700; position: relative; }
.chip { display: inline-block; padding: .14rem .65rem; margin: .3rem .4rem 0 0; border-radius: 10px;
  font-size: .78rem; font-weight: 700; font-family: ui-monospace, Menlo, Consolas, monospace; color: #fff;
  background: rgba(255,255,255,.14); border: 1px solid rgba(255,255,255,.3); box-shadow: inset 0 1px 0 rgba(255,255,255,.35); }
.fix { position: relative; margin-top: 1rem; padding: .85rem 1.1rem; border-radius: 16px; line-height: 1.6;
  background: linear-gradient(135deg, rgba(74,222,128,.22), rgba(74,222,128,.06));
  border: 1px solid rgba(74,222,128,.45); box-shadow: inset 0 1px 0 rgba(255,255,255,.3); }

.summary { padding: 1.1rem 1.4rem; margin-bottom: 1.1rem; line-height: 1.65; font-size: 1.02rem; }
.ok { padding: 1.2rem 1.4rem; font-weight: 700; margin-bottom: 1rem;
  background: linear-gradient(135deg, rgba(74,222,128,.25), rgba(255,255,255,.05)); border-color: rgba(74,222,128,.5); }

/* ---------- retrieved scenes ---------- */
.scene { padding: .95rem 1.2rem; margin-bottom: .8rem; border-radius: 20px; }
.scene-meta { font-size: .8rem; color: rgba(226,232,255,.7); margin: .2rem 0 .1rem; position: relative; }
.scene-text { position: relative; line-height: 1.55; margin-top: .35rem; }
.bar { height: 7px; border-radius: 7px; background: rgba(255,255,255,.12); overflow: hidden; margin: .5rem 0 .25rem; position: relative; }
.bar > div { height: 100%; border-radius: 7px; background: linear-gradient(90deg,#8b5cf6,#ec4899,#38bdf8); box-shadow: 0 0 12px rgba(236,72,153,.7); }

/* ---------- explorer ---------- */
.tbl-wrap { padding: .6rem; overflow-x: auto; border-radius: 24px; }
table.gt { width: 100%; border-collapse: collapse; position: relative; }
table.gt th { text-align: left; padding: .7rem .9rem; font-size: .72rem; text-transform: uppercase; letter-spacing: .09em;
  color: rgba(226,232,255,.7); border-bottom: 1px solid rgba(255,255,255,.18); }
table.gt td { padding: .65rem .9rem; font-size: .88rem; border-bottom: 1px solid rgba(255,255,255,.07); vertical-align: top; }
table.gt tr:hover td { background: rgba(255,255,255,.06); }
.day-row { display: flex; gap: 1rem; margin-bottom: .9rem; align-items: flex-start; }
.day-badge { min-width: 78px; text-align: center; padding: .55rem .4rem; font-weight: 900; font-size: .9rem; border-radius: 16px; color: #fff;
  background: linear-gradient(135deg, rgba(139,92,246,.75), rgba(236,72,153,.75)); border: 1px solid rgba(255,255,255,.35);
  box-shadow: 0 0 22px rgba(139,92,246,.5), inset 0 1px 0 rgba(255,255,255,.5); }
.day-items { flex: 1; display: flex; flex-wrap: wrap; gap: .55rem; }
.day-item { padding: .45rem .8rem; font-size: .82rem; border-radius: 12px; background: rgba(255,255,255,.09); border: 1px solid rgba(255,255,255,.2); }
.grid { display: grid; grid-template-columns: repeat(auto-fill,minmax(230px,1fr)); gap: 1rem; }
.char { padding: 1.1rem; border-radius: 22px; }
.avatar { width: 48px; height: 48px; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 900; font-size: 1.2rem; color: #fff;
  background: linear-gradient(135deg,#8b5cf6,#ec4899); border: 2px solid rgba(255,255,255,.55); box-shadow: 0 0 22px rgba(236,72,153,.55); margin-bottom: .6rem; position: relative; }

/* ---------- how it works ---------- */
.steps { display: grid; grid-template-columns: repeat(3,1fr); gap: 1rem; margin-top: .6rem; }
.step { padding: 1.2rem 1.3rem; border-radius: 22px; }
.step .num { font-size: 1.7rem; }
.step b { display: block; margin: .3rem 0 .2rem; font-size: 1.02rem; position: relative; }
.step span.d { font-size: .86rem; color: rgba(226,232,255,.75); position: relative; }

/* ---------- streamlit widgets -> glass ---------- */
section[data-testid="stSidebar"] { background: rgba(255,255,255,.05); backdrop-filter: blur(30px) saturate(160%);
  -webkit-backdrop-filter: blur(30px) saturate(160%); border-right: 1px solid rgba(255,255,255,.14); z-index: 2; }
section[data-testid="stSidebar"] > div { background: transparent; }

.stTabs [data-baseweb="tab-list"] { gap: 6px; padding: 6px; border-radius: 18px; background: rgba(255,255,255,.07);
  border: 1px solid rgba(255,255,255,.18); backdrop-filter: blur(16px); box-shadow: inset 0 1px 0 rgba(255,255,255,.3); }
.stTabs [data-baseweb="tab"] { border-radius: 13px; padding: .55rem 1.2rem; font-weight: 700; color: rgba(226,232,255,.75); }
.stTabs [aria-selected="true"] { color: #fff; background: rgba(255,255,255,.2); box-shadow: inset 0 1px 0 rgba(255,255,255,.5), 0 4px 18px rgba(0,0,0,.3); }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

div[data-baseweb="textarea"], div[data-baseweb="base-input"], div[data-baseweb="select"] > div {
  background: rgba(255,255,255,.08) !important; border: 1px solid rgba(255,255,255,.25) !important;
  border-radius: 18px !important; backdrop-filter: blur(14px); box-shadow: inset 0 1px 0 rgba(255,255,255,.25); }
div[data-baseweb="textarea"]:focus-within { border-color: rgba(236,72,153,.8) !important; box-shadow: 0 0 0 3px rgba(236,72,153,.25) !important; }
.stTextArea textarea { background: transparent !important; color: #fff !important; font-size: 1rem; }
.stTextArea textarea::placeholder { color: rgba(226,232,255,.5); }
div[data-baseweb="select"] * { color: #fff; }
span[data-baseweb="tag"] { background: rgba(139,92,246,.55) !important; color: #fff !important; border-radius: 10px; }
div[data-baseweb="popover"] ul, div[data-baseweb="popover"] li { background: #1a1533 !important; color: #fff !important; }
div[data-baseweb="popover"] li:hover { background: #2d2557 !important; }

div.stButton > button, .stDownloadButton > button {
  width: 100%; border-radius: 16px; font-weight: 700; color: #fff; padding: .6rem 1rem;
  background: linear-gradient(135deg, rgba(255,255,255,.16), rgba(255,255,255,.05));
  border: 1px solid rgba(255,255,255,.28); backdrop-filter: blur(14px);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.4), 0 6px 20px rgba(0,0,0,.3);
  transition: transform .25s cubic-bezier(.2,.8,.2,1), box-shadow .25s, border-color .25s; }
div.stButton > button:hover, .stDownloadButton > button:hover { transform: translateY(-2px); border-color: rgba(255,255,255,.55);
  box-shadow: inset 0 1px 0 rgba(255,255,255,.5), 0 10px 28px rgba(0,0,0,.4); color: #fff; }
div.stButton > button p, .stDownloadButton > button p { color: #fff; }
div.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  background: linear-gradient(135deg, rgba(139,92,246,.95), rgba(236,72,153,.95)); border: 1px solid rgba(255,255,255,.5);
  box-shadow: 0 0 30px rgba(168,85,247,.55), inset 0 1px 0 rgba(255,255,255,.6); font-size: 1.02rem; padding: .75rem 1.6rem; }
div.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { box-shadow: 0 0 44px rgba(236,72,153,.75), inset 0 1px 0 rgba(255,255,255,.7); }

[data-testid="stExpander"] { background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.2); border-radius: 22px;
  backdrop-filter: blur(18px); box-shadow: inset 0 1px 0 rgba(255,255,255,.3); overflow: hidden; }
[data-testid="stExpander"] details { border: none; }
[data-testid="stExpander"] summary:hover { background: rgba(255,255,255,.06); }
div[data-testid="stAlert"] { border-radius: 18px; backdrop-filter: blur(14px); }

@media (max-width: 860px) { .stats, .steps { grid-template-columns: repeat(2,1fr); } .hero-title { font-size: 1.8rem; } .hero { padding: 1.5rem; } }
@media (prefers-reduced-motion: reduce) { .stApp::before, .glass, .dot { animation: none; } }
</style>
"""
st.markdown(CSS, unsafe_allow_html=True)

SEV = {"High": "239,68,68", "Medium": "245,158,11", "Low": "34,197,94"}
SEV_HEX = {"High": "#f87171", "Medium": "#fbbf24", "Low": "#4ade80"}
TYPE_ICON = {
    "Character Contradiction": "🧑",
    "Object Continuity": "🎒",
    "Timeline Conflict": "⏳",
    "Dialogue Conflict": "💬",
    "Storyline Inconsistency": "📖",
}
EXAMPLES = [
    ("🚗 Car", "Does Arjun's car stay consistent across episodes?"),
    ("🔑 Key", "Does Meera know about the brass key before Arjun tells her?"),
    ("⏳ Shipment", "Are there timeline conflicts about the shipment arrival?"),
    ("💬 Rao & Kiran", "Does Inspector Rao's relationship with Kiran stay consistent?"),
    ("🔫 Revolver", "Is Arjun's revolver handled consistently?"),
]


# ====================================================================== backend (unchanged logic)
@st.cache_resource(show_spinner="Loading embedding model and vector database (first time takes a while)...")
def get_engine():
    return create_engine(config.get_api_key())


@st.cache_data(show_spinner=False)
def get_scenes():
    return load_scenes(config.SCRIPT_PATH)


@st.cache_data(show_spinner=False, ttl=3600)
def run_query(query: str):
    return get_engine().analyze(query)


def set_query(q: str):
    st.session_state["query_text"] = q


# ====================================================================== html helpers
def esc(x) -> str:
    return html.escape(str(x))


def chips(items) -> str:
    return "".join(f'<span class="chip">{esc(i)}</span>' for i in items)


def stat(n, label, accent="#c4b5fd", icon="", delay=0.0) -> str:
    return (
        f'<div class="glass stat" style="--accent:{accent};animation-delay:{delay}s">'
        f'<div class="ic">{icon}</div><div class="n">{esc(n)}</div><div class="l">{esc(label)}</div></div>'
    )


def contradiction_card(i: int, c: dict) -> str:
    icon = TYPE_ICON.get(c["type"], "📌")
    scenes = chips(c["related_scenes"]) if c["related_scenes"] else "<span style='opacity:.6'>none listed</span>"
    return (
        f'<div class="glass card" style="--rgb:{SEV[c["severity"]]};animation-delay:{i * 0.09}s">'
        f'<div class="card-head"><div class="card-title">{icon} #{i} &nbsp;{esc(c["type"])}</div>'
        f'<span class="sev">● {esc(c["severity"]).upper()}</span></div>'
        f'<div class="card-body">{esc(c["explanation"])}</div>'
        f'<div class="label">Related scenes</div><div>{scenes}</div>'
        f'<div class="fix"><div class="label">💡 Suggested fix</div>{esc(c["suggested_fix"])}</div>'
        f"</div>"
    )


def scene_card(s: dict, i: int) -> str:
    pct = max(0, min(100, int(float(s["score"]) * 100)))
    return (
        f'<div class="glass scene" style="animation-delay:{i * 0.06}s">'
        f'<span class="chip">{esc(s["scene_id"])}</span>'
        f'<div class="scene-meta">Day {esc(s["timeline_day"])} · {esc(s["location"])} · {esc(", ".join(s["characters"]))}</div>'
        f'<div class="bar"><div style="width:{pct}%"></div></div>'
        f'<div class="scene-meta">similarity {esc(s["score"])}</div>'
        f'<div class="scene-text">{esc(s["text"])}</div></div>'
    )


def render_result(query: str, result: dict):
    report = result["report"]
    cons = report["contradictions"]
    st.markdown("### 📋 Contradiction Report")
    if report["summary"]:
        st.markdown(f'<div class="glass summary">🧠 {esc(report["summary"])}</div>', unsafe_allow_html=True)

    counts = {k: sum(1 for c in cons if c["severity"] == k) for k in SEV}
    st.markdown(
        '<div class="stats stats3">'
        + stat(counts["High"], "High severity", SEV_HEX["High"], "🔴", 0.0)
        + stat(counts["Medium"], "Medium severity", SEV_HEX["Medium"], "🟠", 0.08)
        + stat(counts["Low"], "Low severity", SEV_HEX["Low"], "🟢", 0.16)
        + "</div>",
        unsafe_allow_html=True,
    )
    if not cons:
        st.markdown('<div class="glass ok">✅ No contradictions found in the retrieved scenes.</div>', unsafe_allow_html=True)
    for i, c in enumerate(cons, start=1):
        st.markdown(contradiction_card(i, c), unsafe_allow_html=True)

    c1, _ = st.columns([1, 2])
    c1.download_button(
        "⬇️ Download report (JSON)",
        data=json.dumps({"query": query, **result}, indent=2, ensure_ascii=False),
        file_name="consistency_report.json",
        mime="application/json",
    )
    with st.expander(f"🎞️ Retrieved scenes (top {len(result['retrieved'])})"):
        st.markdown("".join(scene_card(s, i) for i, s in enumerate(result["retrieved"])), unsafe_allow_html=True)


def how_it_works() -> str:
    items = [
        ("🔎", "1 · Retrieve", "Your question is embedded and the 5 most relevant scenes are pulled from Qdrant."),
        ("🧠", "2 · Reason", "Gemini compares those scenes and hunts for character, object, dialogue and timeline conflicts."),
        ("📋", "3 · Report", "You get severity-ranked contradictions with related scenes and suggested fixes."),
    ]
    cards = "".join(
        f'<div class="glass step" style="animation-delay:{i * 0.1}s"><div class="num">{ic}</div><b>{t}</b><span class="d">{d}</span></div>'
        for i, (ic, t, d) in enumerate(items)
    )
    return f'<div class="steps">{cards}</div>'


# ====================================================================== data
try:
    SCENES = get_scenes()
except Exception as exc:
    st.error(f"Could not load script data: {exc}")
    st.stop()
CHARS = character_index(SCENES)

# ====================================================================== sidebar
with st.sidebar:
    st.markdown("## ⚙️ Control Panel")
    has_key = bool(config.get_api_key())
    st.markdown(f"**Gemini API key:** {'✅ found' if has_key else '❌ missing (.env)'}")
    st.markdown(f"**Model:** `{config.LLM_MODEL}`")
    st.markdown(f"**Embeddings:** `{config.EMBED_MODEL_NAME}`")
    if st.button("🔄 Rebuild vector index"):
        st.cache_data.clear()
        try:
            with st.spinner("Rebuilding index..."):
                get_engine().rebuild()
            st.success("Index rebuilt.")
        except EngineError as exc:
            st.error(str(exc))
        except Exception as exc:
            st.error(f"Rebuild failed: {exc}")
    history = st.session_state.get("history", [])
    if history:
        st.divider()
        st.markdown("#### 🕘 Recent queries")
        for h in reversed(history[-5:]):
            st.button(h, key=f"hist_{h}", on_click=set_query, args=(h,))

# ====================================================================== hero + stats
st.markdown(
    '<div class="glass hero"><div class="hero-title">Script Consistency<br>Checker AI</div>'
    '<div class="hero-sub">Find plot holes, prop errors and timeline conflicts across episodes - before production does.</div>'
    f'<span class="pill"><span class="dot"></span>Live · {esc(config.LLM_MODEL)}</span>'
    '<span class="pill">RAG</span><span class="pill">LlamaIndex</span><span class="pill">Qdrant</span>'
    '<span class="pill">BGE embeddings</span><span class="pill">Streamlit</span></div>',
    unsafe_allow_html=True,
)
episodes = len({s["episode"] for s in SCENES})
days = max(s["timeline_day"] for s in SCENES)
st.markdown(
    '<div class="stats">'
    + stat(len(SCENES), "Scenes indexed", "#c4b5fd", "🎞️", 0.0)
    + stat(episodes, "Episodes", "#f9a8d4", "📺", 0.07)
    + stat(len(CHARS), "Characters", "#fdba74", "🧑‍🤝‍🧑", 0.14)
    + stat(days, "Timeline days", "#86efac", "🗓️", 0.21)
    + "</div>",
    unsafe_allow_html=True,
)

# ====================================================================== tabs
tab_check, tab_meta = st.tabs(["🔍 Consistency Check", "🗂️ Script Metadata Explorer"])

with tab_check:
    st.markdown("**Try an example**")
    cols = st.columns(len(EXAMPLES))
    for col, (label, q) in zip(cols, EXAMPLES):
        col.button(label, key=f"ex_{label}", on_click=set_query, args=(q,), help=q)

    query = st.text_area(
        "Ask a continuity question",
        key="query_text",
        height=100,
        placeholder="e.g. Does Arjun's car stay consistent across episodes?",
    )
    if st.button("✨ Analyze script", type="primary"):
        q = query.strip()
        if not q:
            st.warning("Please enter a query.")
        else:
            try:
                with st.spinner("Retrieving relevant scenes and reasoning with Gemini..."):
                    res = run_query(q)
                st.session_state["last"] = {"query": q, "result": res}
                hist = st.session_state.setdefault("history", [])
                if q in hist:
                    hist.remove(q)
                hist.append(q)
            except EngineError as exc:
                st.session_state.pop("last", None)
                st.error(str(exc))
            except Exception as exc:
                st.session_state.pop("last", None)
                st.error(f"Unexpected error: {exc}")

    last = st.session_state.get("last")
    if last:
        st.divider()
        st.caption(f"Query: {last['query']}")
        render_result(last["query"], last["result"])
    else:
        st.markdown("### How it works")
        st.markdown(how_it_works(), unsafe_allow_html=True)

with tab_meta:
    f1, f2 = st.columns(2)
    eps = f1.multiselect("Filter by episode", sorted({s["episode"] for s in SCENES}))
    chars = f2.multiselect("Filter by character", sorted(CHARS))
    view = [
        s for s in SCENES
        if (not eps or s["episode"] in eps) and (not chars or any(c in s["characters"] for c in chars))
    ]
    st.markdown("#### 🎞️ Scenes")
    if view:
        rows = "".join(
            f'<tr><td><span class="chip">{esc(s["scene_id"])}</span></td><td>{esc(s["episode"])}</td>'
            f'<td>{esc(s["timeline_day"])}</td><td>{esc(s["location"])}</td><td>{esc(", ".join(s["characters"]))}</td></tr>'
            for s in view
        )
        st.markdown(
            '<div class="glass tbl-wrap"><table class="gt"><thead><tr><th>Scene</th><th>Episode</th><th>Day</th>'
            f"<th>Location</th><th>Characters</th></tr></thead><tbody>{rows}</tbody></table></div>",
            unsafe_allow_html=True,
        )
    else:
        st.info("No scenes match the selected filters.")

    st.markdown("#### ⏳ Story timeline")
    by_day = {}
    for s in SCENES:
        by_day.setdefault(s["timeline_day"], []).append(s)
    rows = []
    for d in sorted(by_day):
        items = "".join(
            f'<div class="day-item"><b>{esc(s["scene_id"])}</b> · {esc(s["location"])}</div>' for s in by_day[d]
        )
        rows.append(f'<div class="day-row"><div class="day-badge">Day {d}</div><div class="day-items">{items}</div></div>')
    st.markdown("".join(rows), unsafe_allow_html=True)

    st.markdown("#### 🧑‍🤝‍🧑 Characters")
    cards = "".join(
        f'<div class="glass char" style="animation-delay:{i * 0.05}s"><div class="avatar">{esc(name[:1].upper())}</div>'
        f'<b style="position:relative">{esc(name)}</b><div class="scene-meta">{len(ids)} scene(s)</div>{chips(ids)}</div>'
        for i, (name, ids) in enumerate(CHARS.items())
    )
    st.markdown(f'<div class="grid">{cards}</div>', unsafe_allow_html=True)
