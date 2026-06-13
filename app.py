import streamlit as st
import os

# Auto-detect LLM provider based on available API key
AI_CONNECTED = False
AI_STATUS_TEXT = "AI Disconnected"
AI_STATUS_COLOR = "#ef4444"
if os.environ.get("GROQ_API_KEY"):
    from agent_groq import run_agent
    LLM_PROVIDER = "Groq"
    LLM_MODEL = os.environ.get("GROQ_MODEL", "groq-1.5-mini")
    LLM_BADGE_COLOR = "#2f69ff"
    AI_CONNECTED = True
elif os.environ.get("GEMINI_API_KEY"):
    from agent_gemini import run_agent
    LLM_PROVIDER = "Google Gemini"
    LLM_MODEL = "gemini-2.0-flash"
    LLM_BADGE_COLOR = "#1a73e8"
    AI_CONNECTED = True
elif os.environ.get("ANTHROPIC_API_KEY"):
    from agent import run_agent
    LLM_PROVIDER = "Claude (Anthropic)"
    LLM_MODEL = "claude-sonnet-4-5"
    LLM_BADGE_COLOR = "#c4692a"
    AI_CONNECTED = True
else:
    st.error("⚠️ No API key found. Set GROQ_API_KEY, GEMINI_API_KEY, or ANTHROPIC_API_KEY in your environment.")
    st.stop()

if AI_CONNECTED:
    AI_STATUS_TEXT = "AI Connected"
    AI_STATUS_COLOR = "#10b981"

st.set_page_config(
    page_title="ReturnIQ — Walmart",
    page_icon="🔄",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    /* Walmart brand colors */
    :root {
        --walmart-blue: #0071CE;
        --walmart-yellow: #FFC220;
        --walmart-dark: #1a1a2e;
        --bg-light: #f4f6f9;
    }

    .stApp { background-color: var(--bg-light); }

    /* Header */
    .header-bar {
        background: linear-gradient(135deg, #0071CE 0%, #004f9a 100%);
        padding: 18px 28px;
        border-radius: 14px;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
        gap: 16px;
        box-shadow: 0 4px 20px rgba(0,113,206,0.25);
    }
    .header-title {
        font-size: 28px;
        font-weight: 800;
        color: white;
        letter-spacing: -0.5px;
    }
    .header-sub {
        font-size: 13px;
        color: rgba(255,255,255,0.75);
        margin-top: 2px;
    }
    .header-badge {
        background: #FFC220;
        color: #1a1a1a;
        font-size: 11px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 20px;
        margin-left: 8px;
    }

    /* Chat messages */
    .chat-container {
        max-height: 520px;
        overflow-y: auto;
        padding: 8px 0;
    }
    .msg-user {
        background: #0071CE;
        color: white;
        padding: 12px 16px;
        border-radius: 18px 18px 4px 18px;
        margin: 6px 0 6px 60px;
        font-size: 14px;
        line-height: 1.5;
        box-shadow: 0 2px 8px rgba(0,113,206,0.2);
    }
    .msg-agent {
        background: white;
        color: #1a1a1a;
        padding: 14px 18px;
        border-radius: 18px 18px 18px 4px;
        margin: 6px 60px 6px 0;
        font-size: 14px;
        line-height: 1.6;
        box-shadow: 0 2px 12px rgba(0,0,0,0.07);
        border-left: 3px solid #0071CE;
    }
    .msg-label-user { font-size: 11px; color: #888; text-align: right; margin-bottom: 2px; }
    .msg-label-agent { font-size: 11px; color: #888; margin-bottom: 2px; }

    /* Tool activity */
    .tool-pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #eef4ff;
        border: 1px solid #c3d8f7;
        color: #0059a8;
        font-size: 12px;
        font-weight: 600;
        padding: 4px 12px;
        border-radius: 20px;
        margin: 3px 3px 3px 0;
    }
    .tool-success { background: #ecfdf5; border-color: #a7f3d0; color: #065f46; }
    .tool-escalate { background: #fff7ed; border-color: #fed7aa; color: #9a3412; }

    /* Sidebar scenario cards */
    .scenario-card {
        background: white;
        border: 1px solid #e5e7eb;
        border-radius: 10px;
        padding: 12px;
        margin-bottom: 8px;
        cursor: pointer;
        transition: all 0.2s;
    }
    .scenario-card:hover { border-color: #0071CE; box-shadow: 0 2px 8px rgba(0,113,206,0.12); }
    .scenario-title { font-weight: 700; font-size: 13px; color: #1a1a1a; }
    .scenario-desc { font-size: 12px; color: #6b7280; margin-top: 2px; }

    /* Status badge */
    .status-dot-green { width: 8px; height: 8px; background: #10b981; border-radius: 50%; display: inline-block; margin-right: 5px; }
    .status-live { font-size: 12px; color: #10b981; font-weight: 600; }

    /* Input area */
    .stTextInput > div > div > input {
        border-radius: 25px !important;
        border: 2px solid #e5e7eb !important;
        padding: 10px 20px !important;
        font-size: 14px !important;
    }
    .stTextInput > div > div > input:focus {
        border-color: #0071CE !important;
        box-shadow: 0 0 0 3px rgba(0,113,206,0.15) !important;
    }

    /* Metrics */
    .metric-card {
        background: white;
        border-radius: 10px;
        padding: 14px;
        text-align: center;
        border: 1px solid #e5e7eb;
    }
    .metric-value { font-size: 22px; font-weight: 800; color: #0071CE; }
    .metric-label { font-size: 11px; color: #6b7280; margin-top: 2px; }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display:none;}
</style>
""", unsafe_allow_html=True)

# ─── Session State ─────────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "agent_messages" not in st.session_state:
    st.session_state.agent_messages = []
if "tool_log" not in st.session_state:
    st.session_state.tool_log = []
if "session_stats" not in st.session_state:
    st.session_state.session_stats = {"resolved": 0, "escalated": 0, "denied": 0}
if "is_thinking" not in st.session_state:
    st.session_state.is_thinking = False
if "chat_input" not in st.session_state:
    st.session_state.chat_input = ""


def format_tool_result_message(tool_name: str, result: dict) -> str:
    if not result:
        return ""

    if tool_name == "generate_return_label":
        return (
            "<strong>✅ Return label generated</strong><br>"
            f"Carrier: {result.get('carrier', 'N/A')}<br>"
            f"Tracking number: {result.get('tracking_number', 'N/A')}<br>"
            f"Expires: {result.get('label_expires', 'N/A')}<br>"
            f"{result.get('drop_off_instructions', '')}<br>"
            f"<a href=\"{result.get('label_url', '#')}\" target=\"_blank\">Download label</a><br>"
            f"<a href=\"{result.get('qr_code', '#')}\" target=\"_blank\">View QR code</a><br>"
            f"<a href=\"{result.get('find_dropoff', '#')}\" target=\"_blank\">Find drop-off location</a>"
        )

    if tool_name == "initiate_refund":
        return (
            "<strong>💰 Refund initiated</strong><br>"
            f"Refund ID: {result.get('refund_id', 'N/A')}<br>"
            f"Amount: ${result.get('amount', '0.00')}<br>"
            f"Payment method: {result.get('payment_method', 'N/A')}<br>"
            f"{result.get('confirmation_message', '')}"
        )

    if tool_name == "send_confirmation":
        details = result.get('details_included', [])
        detail_text = "<br>".join(details) if details else ""
        return (
            "<strong>📧 Confirmation sent</strong><br>"
            f"Recipient: {result.get('recipient', 'N/A')}<br>"
            f"Subject: {result.get('subject', 'N/A')}<br>"
            f"{detail_text}<br>"
            f"{result.get('message', '')}"
        )

    if tool_name == "escalate_to_human":
        return (
            "<strong>🚨 Escalation created</strong><br>"
            f"Ticket ID: {result.get('ticket_id', 'N/A')}<br>"
            f"Reason: {result.get('reason', 'N/A')}<br>"
            f"Estimated response: {result.get('estimated_response', 'N/A')}<br>"
            f"{result.get('message', '')}"
        )

    return ""

# ─── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown(f"""
    <div style='text-align:center; padding: 10px 0 20px;'>
        <div style='font-size:36px;'>🔄</div>
        <div style='font-weight:800; font-size:18px; color:#0071CE;'>ReturnIQ</div>
        <div style='font-size:11px; color:#6b7280;'>Powered by {LLM_PROVIDER}</div>
        <div style='font-size:10px; color:#6b7280; margin-top:4px;'>Model: {LLM_MODEL}</div>
        <div style='margin-top:8px;'>
            <span class='status-dot-green' style='display:inline-block; width:8px; height:8px; background:{AI_STATUS_COLOR}; border-radius:50%; margin-right:4px;'></span>
            <span style='font-size:12px; color:{AI_STATUS_COLOR}; font-weight:600;'>{AI_STATUS_TEXT}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Demo Scenarios")
    st.markdown("<div style='font-size:12px; color:#6b7280; margin-bottom:10px;'>Click to pre-fill a scenario</div>", unsafe_allow_html=True)

    scenarios = [
        {
            "icon": "✅",
            "title": "Standard Return",
            "desc": "Blender — within 90-day window",
            "prompt": "Hi, I want to return my order WM-001. The blender stopped working."
        },
        {
            "icon": "⏰",
            "title": "Expired Window",
            "desc": "Headphones — past return date",
            "prompt": "I need to return my Sony headphones, order WM-002."
        },
        {
            "icon": "🔧",
            "title": "Defective Item",
            "desc": "Coffee maker — not working",
            "prompt": "My coffee maker from order WM-003 is defective, it never heats up. I want a refund."
        },
        {
            "icon": "🚨",
            "title": "High-Value Escalation",
            "desc": "Samsung TV — specialist needed",
            "prompt": "I want to return my Samsung TV, order number WM-004."
        },
        {
            "icon": "🚫",
            "title": "Non-Returnable",
            "desc": "Hazmat — policy blocked",
            "prompt": "Can I return the pool chemicals I ordered? Order WM-005."
        },
    ]

    for s in scenarios:
        if st.button(f"{s['icon']} {s['title']}", key=s['title'], use_container_width=True, help=s['desc']):
            st.session_state.chat_input = s['prompt']

    st.markdown("---")
    st.markdown("### Session Stats")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(f"""<div class='metric-card'>
            <div class='metric-value' style='color:#10b981'>{st.session_state.session_stats['resolved']}</div>
            <div class='metric-label'>Resolved</div>
        </div>""", unsafe_allow_html=True)
    with col2:
        st.markdown(f"""<div class='metric-card'>
            <div class='metric-value' style='color:#f59e0b'>{st.session_state.session_stats['escalated']}</div>
            <div class='metric-label'>Escalated</div>
        </div>""", unsafe_allow_html=True)
    with col3:
        st.markdown(f"""<div class='metric-card'>
            <div class='metric-value' style='color:#ef4444'>{st.session_state.session_stats['denied']}</div>
            <div class='metric-label'>Denied</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### Sample Order IDs")
    for oid, label in [("WM-001", "Blender — $89.99"), ("WM-002", "Headphones — $279.99"),
                        ("WM-003", "Coffee Maker — $129.99"), ("WM-004", "TV — $1,199.99"),
                        ("WM-005", "Pool Chemicals — $49.99")]:
        st.markdown(f"<div style='font-family:monospace; font-size:12px; color:#0071CE; font-weight:700;'>{oid}</div><div style='font-size:11px; color:#6b7280; margin-bottom:6px;'>{label}</div>", unsafe_allow_html=True)

    if st.button("🗑️ Clear Conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.agent_messages = []
        st.session_state.tool_log = []
        st.rerun()

# ─── Main Content ──────────────────────────────────────────────────────────────
st.markdown(f"""
<div class='header-bar'>
    <div style='font-size:32px;'>🔄</div>
    <div>
        <div class='header-title'>ReturnIQ <span class='header-badge'>AI AGENT</span></div>
        <div class='header-sub'>Autonomous Returns Processing · Powered by {LLM_PROVIDER} · Walmart eCommerce</div>
    </div>
</div>
""", unsafe_allow_html=True)

chat_col, tools_col = st.columns([3, 2])

# ─── Chat Column ───────────────────────────────────────────────────────────────
with chat_col:
    st.markdown("#### 💬 Customer Conversation")

    chat_area = st.container()
    with chat_area:
        if not st.session_state.messages:
            st.markdown("""
            <div style='text-align:center; padding:40px 20px; color:#9ca3af;'>
                <div style='font-size:48px; margin-bottom:12px;'>🛍️</div>
                <div style='font-size:16px; font-weight:600; color:#6b7280;'>Ready to handle returns</div>
                <div style='font-size:13px; margin-top:6px;'>Select a demo scenario from the sidebar<br>or type a message below to start</div>
            </div>
            """, unsafe_allow_html=True)
        else:
            for i, msg in enumerate(st.session_state.messages):
                if msg["role"] == "user":
                    st.markdown(f"<div class='msg-label-user'>You</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='msg-user'>{msg['content']}</div>", unsafe_allow_html=True)
                else:
                    st.markdown(f"<div class='msg-label-agent'>🔄 ReturnIQ Agent</div>", unsafe_allow_html=True)
                    st.markdown(f"<div class='msg-agent'>{msg['content']}</div>", unsafe_allow_html=True)

            if st.session_state.is_thinking:
                st.markdown(f"<div class='msg-label-agent'>🔄 ReturnIQ Agent</div>", unsafe_allow_html=True)
                st.markdown(f"<div class='msg-agent' style='opacity:0.7; font-style:italic;'>💭 Thinking...<br><span style='font-size:12px;'>Analyzing your request and checking order details...</span></div>", unsafe_allow_html=True)

    st.markdown("")

    with st.form(key="chat_form", clear_on_submit=True):
        user_input = st.text_input(
            "Message",
            key="chat_input",
            placeholder="e.g. I want to return order WM-001, the blender is broken...",
            label_visibility="collapsed"
        )
        submitted = st.form_submit_button("Send →", use_container_width=True, type="primary")

    if submitted and user_input.strip():
        st.session_state.messages.append({"role": "user", "content": user_input.strip()})
        st.session_state.agent_messages.append({"role": "user", "content": user_input.strip()})
        st.session_state.is_thinking = True
        st.rerun()

    if st.session_state.is_thinking:
        tool_calls_made = []

        def on_tool_call(name, inputs, result):
            tool_calls_made.append({"tool": name, "input": inputs, "result": result})
            st.session_state.tool_log.append({"tool": name, "input": inputs, "result": result})

        response_text = ""
        try:
            response_text, _ = run_agent(st.session_state.agent_messages, on_tool_call=on_tool_call)
        except Exception as exc:
            error_message = str(exc)
            st.error(f"Agent error: {error_message}")
            st.session_state.tool_log.append({
                "tool": "agent_error",
                "input": {"message": st.session_state.agent_messages[-1]["content"]},
                "result": {"error": error_message}
            })
            response_text = "Sorry, I couldn't process your request. Please check the AI connection or API key."

        fallback_warning = "I processed your request but encountered an issue generating a response. Please try again."
        if response_text.strip() == fallback_warning and tool_calls_made:
            response_text = "I completed the requested return steps. Please review the label and refund details shown above."
        elif not response_text.strip():
            response_text = "Sorry, the AI did not return a readable response. Please verify your API connectivity."

        formatted_tool_messages = []
        for tc in tool_calls_made:
            formatted_message = format_tool_result_message(tc["tool"], tc["result"])
            if formatted_message:
                formatted_tool_messages.append(formatted_message)

        if formatted_tool_messages:
            assistant_content = "<br><br>".join(formatted_tool_messages)
            if response_text:
                assistant_content += f"<br><br>{response_text}"
            st.session_state.messages.append({"role": "assistant", "content": assistant_content})
        elif response_text:
            st.session_state.messages.append({"role": "assistant", "content": response_text})

        response_lower = response_text.lower()
        tool_names = [t["tool"] for t in tool_calls_made]
        if "escalate_to_human" in tool_names:
            st.session_state.session_stats["escalated"] += 1
        elif "initiate_refund" in tool_names:
            st.session_state.session_stats["resolved"] += 1
        elif any(w in response_lower for w in ["not eligible", "cannot be returned", "non-returnable", "expired"]):
            st.session_state.session_stats["denied"] += 1

        st.session_state.is_thinking = False
        st.rerun()

# ─── Tools Activity Column ─────────────────────────────────────────────────────
with tools_col:
    st.markdown("#### ⚙️ Agent Activity")

    if not st.session_state.tool_log:
        st.markdown("""
        <div style='background:white; border-radius:12px; padding:30px 20px; text-align:center; border:1px solid #e5e7eb;'>
            <div style='font-size:36px; margin-bottom:10px;'>🤖</div>
            <div style='font-size:13px; color:#6b7280;'>Tool executions will appear here<br>as the agent processes requests</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        for i, tc in enumerate(reversed(st.session_state.tool_log[-10:])):
            tool_icons = {
                "lookup_order": ("🔍", "Order Lookup"),
                "check_return_eligibility": ("✅", "Eligibility Check"),
                "generate_return_label": ("🏷️", "Label Generated"),
                "initiate_refund": ("💰", "Refund Initiated"),
                "send_confirmation": ("📧", "Confirmation Sent"),
                "escalate_to_human": ("🚨", "Escalated"),
            }
            icon, label = tool_icons.get(tc["tool"], ("⚙️", tc["tool"]))

            is_escalate = tc["tool"] == "escalate_to_human"
            is_success = tc["result"].get("success", True)

            card_style = "border-left: 3px solid #f59e0b;" if is_escalate else "border-left: 3px solid #10b981;"
            badge_color = "#fff7ed" if is_escalate else "#ecfdf5"
            badge_text_color = "#9a3412" if is_escalate else "#065f46"

            with st.expander(f"{icon} {label}", expanded=(i == 0)):
                st.markdown(f"""
                <div style='background:{badge_color}; border-radius:8px; padding:10px 12px; margin-bottom:8px; {card_style}'>
                    <div style='font-size:11px; font-weight:700; color:{badge_text_color}; text-transform:uppercase; letter-spacing:0.5px;'>
                        {tc['tool'].replace('_', ' ').title()}
                    </div>
                </div>
                """, unsafe_allow_html=True)

                st.markdown("**Input:**")
                st.json(tc["input"])
                st.markdown("**Output:**")
                st.json(tc["result"])

    st.markdown("---")
    st.markdown("#### 📋 How It Works")
    steps = [
        ("1", "Customer describes return", "#0071CE"),
        ("2", "Agent looks up order in OMS", "#0071CE"),
        ("3", "Checks eligibility vs policy", "#0071CE"),
        ("4", "Generates return label", "#0071CE"),
        ("5", "Initiates refund automatically", "#0071CE"),
        ("6", "Sends email confirmation", "#10b981"),
    ]
    for num, step, color in steps:
        st.markdown(f"""
        <div style='display:flex; align-items:center; gap:10px; margin-bottom:8px;'>
            <div style='width:24px; height:24px; background:{color}; color:white; border-radius:50%;
                        display:flex; align-items:center; justify-content:center;
                        font-size:11px; font-weight:800; flex-shrink:0;'>{num}</div>
            <div style='font-size:13px; color:#374151;'>{step}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("""
    <div style='background:#eff6ff; border:1px solid #bfdbfe; border-radius:8px; padding:12px; margin-top:12px;'>
        <div style='font-size:12px; color:#1e40af; font-weight:600;'>Zero human agents involved</div>
        <div style='font-size:11px; color:#3b82f6; margin-top:4px;'>70% of returns fully resolved autonomously in &lt;60 seconds</div>
    </div>
    """, unsafe_allow_html=True)
