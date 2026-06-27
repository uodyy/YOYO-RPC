"""
app.py — Discord Username Checker Dashboard (Token Rotation Edition)

Stability: entire log rendered as one Markdown string into a single
st.empty() placeholder — no per-row st calls that thrash the DOM.
"""

import os
import queue
import threading
import time

import streamlit as st

from checker import DiscordChecker, load_tokens, validate_token

# ---------------------------------------------------------------------------
# Page config
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="Discord Checker",
    page_icon="🔍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Session-state bootstrap
# ---------------------------------------------------------------------------

def _init() -> None:
    defaults = {
        "running":       False,
        "log":           [],
        "available":     [],
        "stats":         {"checked": 0, "available": 0, "taken": 0, "errors": 0, "switches": 0},
        "log_queue":     queue.Queue(),
        "stop_event":    threading.Event(),
        "valid_tokens":  [],
        "token_status":  [],   # list of {"token_tail", "account"} for validated tokens
        "tokens_loaded": False,
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v

_init()

# ---------------------------------------------------------------------------
# Load and validate tokens once per session
# ---------------------------------------------------------------------------

if not st.session_state.tokens_loaded:
    raw = load_tokens()
    valid, status = [], []
    for tok in raw:
        v = validate_token(tok)
        tail = f"…{tok[-8:]}"
        if v["ok"]:
            valid.append(tok)
            status.append({"token_tail": tail, "account": v["username"], "state": "ready"})
    st.session_state.valid_tokens  = valid
    st.session_state.token_status  = status
    st.session_state.tokens_loaded = True

# ---------------------------------------------------------------------------
# Drain the background queue into session state
# ---------------------------------------------------------------------------

def drain_queue() -> None:
    s = st.session_state.stats
    while True:
        try:
            msg = st.session_state.log_queue.get_nowait()
        except queue.Empty:
            break

        st.session_state.log.append(msg)
        mtype = msg.get("type")

        if mtype == "available":
            s["available"] += 1
            s["checked"]   += 1
            st.session_state.available.append(msg["username"])
        elif mtype == "taken":
            s["taken"]   += 1
            s["checked"] += 1
        elif mtype == "error":
            s["errors"]  += 1
            s["checked"] += 1
        elif mtype == "rate_limit" and msg.get("switching"):
            s["switches"] += 1
        elif mtype == "done":
            st.session_state.running = False

    if len(st.session_state.log) > 200:
        st.session_state.log = st.session_state.log[-200:]

# ---------------------------------------------------------------------------
# Build log markdown — one string, no per-row st calls
# ---------------------------------------------------------------------------

def build_log_md(messages: list) -> str:
    icons = {
        "checking":      "🔄",
        "available":     "✅",
        "taken":         "❌",
        "rate_limit":    "⚠️",
        "token_invalid": "🚫",
        "all_cooling":   "❄️",
        "error":         "🔴",
        "wait":          "⏳",
        "done":          "🏁",
    }
    lines = []
    for msg in reversed(messages[-100:]):
        mtype    = msg.get("type", "")
        username = msg.get("username", "")
        tail     = msg.get("token_tail", "")
        icon     = icons.get(mtype, "•")
        token_str = f"  `[{tail}]`" if tail else ""

        if mtype == "checking":
            lines.append(f"{icon} Checking **`{username}`** …{token_str}")
        elif mtype == "available":
            lines.append(f"{icon} **`{username}`** — **Available** ← saved")
        elif mtype == "taken":
            lines.append(f"{icon} `{username}` — Taken{token_str}")
        elif mtype == "rate_limit":
            wait   = msg.get("wait", 30)
            switch = "— switching token ↩" if msg.get("switching") else f"— all tokens cooling {wait}s"
            lines.append(f"{icon} Rate limited on {tail}  {switch}")
        elif mtype == "token_invalid":
            lines.append(f"{icon} Token `{tail}` is invalid — removed from rotation")
        elif mtype == "all_cooling":
            wait = msg.get("wait", 0)
            lines.append(f"{icon} All tokens on cooldown — resuming in {wait}s …")
        elif mtype == "error":
            lines.append(f"{icon} `{username}` — Error: {msg.get('detail', '')}{token_str}")
        elif mtype == "wait":
            lines.append(f"{icon} Waiting {msg.get('seconds', 0)}s …")
        elif mtype == "done":
            lines.append(f"{icon} **Run complete**")

    return "\n\n".join(lines) if lines else "_No activity yet. Press ▶ Start._"


def build_available_md(names: list) -> str:
    if not names:
        return "_No available usernames found yet._"
    return "\n".join(f"- **`{n}`**" for n in reversed(names))

# ---------------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------------

# ── Sidebar ──────────────────────────────────────────────────────────────

with st.sidebar:
    st.title("🔍 Discord Checker")
    st.markdown("---")

    # Token pool status
    valid_tokens = st.session_state.valid_tokens
    token_status = st.session_state.token_status

    if not valid_tokens:
        st.error(
            "No valid tokens found.\n\n"
            "**Add tokens to `tokens.txt`** (one per line) "
            "or set the `DISCORD_TOKEN` secret, then restart."
        )
    else:
        st.success(f"✅ **{len(valid_tokens)} token(s) active**")
        with st.expander("Token pool", expanded=False):
            for t in token_status:
                st.caption(f"• `{t['token_tail']}`  →  **{t['account']}**")
        st.caption("Add more tokens to `tokens.txt` to improve rotation.")

    st.markdown("---")

    # Stats
    s = st.session_state.stats
    st.metric("Checked",         s["checked"])
    c1, c2 = st.columns(2)
    c1.metric("Available",       s["available"])
    c2.metric("Taken",           s["taken"])
    c3, c4 = st.columns(2)
    c3.metric("Errors",          s["errors"])
    c4.metric("Token Switches",  s["switches"])

    # Seen tracker progress
    import os as _os
    seen_file = "discord-checker/seen.txt"
    if not _os.path.isfile(seen_file):
        seen_file = "seen.txt"
    seen_count = 0
    if _os.path.isfile(seen_file):
        with open(seen_file) as _f:
            seen_count = sum(1 for ln in _f if ln.strip())
    total_space = 36 ** 4
    pct = (seen_count / total_space) * 100
    st.markdown("---")
    st.caption(f"**Seen tracker**")
    st.progress(min(pct / 100, 1.0), text=f"{seen_count:,} / {total_space:,} ({pct:.3f}%)")
    st.caption(f"{total_space - seen_count:,} names remaining")

    st.markdown("---")

    can_start = bool(valid_tokens) and not st.session_state.running
    btn_start = st.button("▶ Start", type="primary",  use_container_width=True, disabled=not can_start)
    btn_stop  = st.button("⏹ Stop",  type="secondary", use_container_width=True, disabled=not st.session_state.running)

    st.markdown("---")
    st.caption("Safe/Slow mode — 25–35 s random delay per check.\nToken rotation kicks in on 429.")

# ── Main area ─────────────────────────────────────────────────────────────

st.markdown("## Discord Username Checker")
st.markdown("---")

col_log, col_results = st.columns([3, 2], gap="large")

with col_log:
    st.subheader("📋 Live Log")
    log_placeholder = st.empty()

with col_results:
    st.subheader("✅ Available Usernames")
    avail_count_ph = st.empty()
    avail_list_ph  = st.empty()
    st.markdown("---")
    dl_ph = st.empty()

# ---------------------------------------------------------------------------
# Drain + render
# ---------------------------------------------------------------------------

drain_queue()
log_placeholder.markdown(build_log_md(st.session_state.log))

if st.session_state.available:
    avail_count_ph.success(f"**{len(st.session_state.available)}** username(s) found")
    avail_list_ph.markdown(build_available_md(st.session_state.available))
    dl_ph.download_button(
        label="⬇ Download yoyo.txt",
        data="\n".join(st.session_state.available),
        file_name="yoyo.txt",
        mime="text/plain",
        use_container_width=True,
    )
else:
    avail_count_ph.info("Available usernames will appear here as they are found.")

# ---------------------------------------------------------------------------
# Button handlers
# ---------------------------------------------------------------------------

if btn_start and can_start:
    st.session_state.log       = []
    st.session_state.available = []
    st.session_state.stats     = {"checked": 0, "available": 0, "taken": 0, "errors": 0, "switches": 0}
    st.session_state.log_queue  = queue.Queue()
    st.session_state.stop_event = threading.Event()
    st.session_state.running    = True

    checker = DiscordChecker(
        tokens=st.session_state.valid_tokens,
        log_queue=st.session_state.log_queue,
        stop_event=st.session_state.stop_event,
    )
    threading.Thread(target=checker.run, daemon=True).start()
    st.rerun()

if btn_stop and st.session_state.running:
    st.session_state.stop_event.set()
    st.session_state.running = False
    st.rerun()

# ---------------------------------------------------------------------------
# Auto-refresh while running
# ---------------------------------------------------------------------------

if st.session_state.running:
    time.sleep(1)
    st.rerun()
