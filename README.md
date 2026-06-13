# ReturnIQ — Autonomous Returns Assistant for Walmart

**ReturnIQ** is an AI-powered autonomous returns processing system that handles customer return requests end-to-end without human intervention. It leverages large language models (Claude, Gemini, or Groq) to intelligently manage order lookups, eligibility checks, label generation, refund initiation, and customer confirmations.

## ✨ Features

- **Autonomous Returns Processing** — Handles 70% of returns fully automatically in < 60 seconds
- **Multi-LLM Support** — Works with Claude (Anthropic), Google Gemini, or Groq
- **Tool-Based Architecture** — Implements structured tool use for order management, policy enforcement, and refunds
- **Real-Time Chat UI** — Streamlit-powered conversational interface with live agent activity tracking
- **Dynamic Response Mapping** — Tool outputs (labels, refunds, confirmations) rendered directly in the chat
- **Policy Enforcement** — Automatic 90-day return window validation, high-value escalation, non-returnable category blocking
- **Demo Scenarios** — Pre-configured return scenarios for testing (standard, expired, defective, high-value, hazmat)

## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- API key for one of: `GROQ_API_KEY`, `GEMINI_API_KEY`, or `ANTHROPIC_API_KEY`

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Sumanth-Garimella/returniq-prototype.git
   cd returniq-prototype
   ```

2. **Create a virtual environment** (optional but recommended)
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On macOS/Linux
   # or
   venv\Scripts\activate  # On Windows
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   ```
   Then edit `.env` and add your API key:
   ```
   GROQ_API_KEY=your_key_here
   # or
   GEMINI_API_KEY=your_key_here
   # or
   ANTHROPIC_API_KEY=your_key_here
   ```

5. **Run the app**
   ```bash
   streamlit run app.py
   ```

The app will start at `http://localhost:8501`

## 📋 Demo Order IDs

Test the system with these pre-configured orders:

| Order ID | Item | Price | Notes |
|----------|------|-------|-------|
| WM-001 | Blender | $89.99 | Standard return (within 90 days) |
| WM-002 | Headphones | $279.99 | Expired return window |
| WM-003 | Coffee Maker | $129.99 | Defective item |
| WM-004 | TV | $1,199.99 | High-value item (escalation) |
| WM-005 | Pool Chemicals | $49.99 | Non-returnable (hazmat) |

## 🏗️ Project Structure

```
.
├── app.py                 # Streamlit UI application
├── agent.py              # Claude (Anthropic) agent
├── agent_gemini.py       # Google Gemini agent
├── agent_groq.py         # Groq LLM agent
├── tools.py              # Tool implementations (order lookup, refunds, labels, etc.)
├── requirements.txt      # Python dependencies
├── .env.example          # Environment variable template
├── data/
│   ├── orders.json       # Mock order database
│   └── policy.json       # Walmart return policy rules
└── run.sh               # Quick-start shell script
```

## 🔧 How It Works

### Agent Flow

1. **Customer Input** — User describes their return request
2. **Order Lookup** — Agent retrieves order from mock database
3. **Eligibility Check** — Validates against return policy (90-day window, category restrictions, value thresholds)
4. **Label Generation** — Creates prepaid shipping label with QR code
5. **Refund Initiation** — Processes refund to original payment method
6. **Confirmation** — Sends email confirmation with label and refund details

### Special Cases

- **High-Value Items (>$500)** — Automatically escalated to human specialist
- **Non-Returnable Categories** — Hazmat, restricted items blocked with explanations
- **Expired Return Window** — Customer notified with alternatives (warranty, resale program)

### Tool Calls

The agent uses these tools to process returns:

- `lookup_order` — Retrieve order details
- `check_return_eligibility` — Validate against policy
- `generate_return_label` — Create shipping label
- `initiate_refund` — Process refund transaction
- `send_confirmation` — Email confirmation to customer
- `escalate_to_human` — Escalate complex cases

## 📦 Dependencies

- `streamlit` — UI framework
- `anthropic` — Claude API client
- `google-generativeai` — Gemini API client
- `requests` — HTTP requests for Groq API

See `requirements.txt` for full list.

## 🔐 Environment Variables

```bash
# API Key (choose one)
GROQ_API_KEY=gsk_...           # For Groq
GEMINI_API_KEY=AIzaSy...       # For Google Gemini
ANTHROPIC_API_KEY=sk-ant-...   # For Claude

# Optional
GROQ_API_URL=https://api.groq.com/openai/v1/chat/completions
GROQ_MODEL=llama-3.3-70b-versatile
```

## 📊 Session Statistics

The UI tracks:
- **Resolved** — Returns completed autonomously with refund
- **Escalated** — Cases referred to human specialists
- **Denied** — Returns rejected per policy

## 🧪 Testing

Run the included scenarios from the sidebar:

1. **Standard Return** — Blender within 90-day window (✅ Success)
2. **Expired Window** — Headphones past return date (❌ Denied)
3. **Defective Item** — Coffee maker not working (✅ Success)
4. **High-Value Escalation** — Samsung TV (🚨 Escalated)
5. **Non-Returnable** — Pool chemicals (🚫 Blocked)

## 🎨 UI Features

- **Chat Interface** — Styled Walmart-blue conversational view
- **Agent Activity Panel** — Real-time tool execution tracking
- **Process Flow** — Step-by-step breakdown of return handling
- **Session Stats** — Running counters for resolved/escalated/denied cases

## 🤝 Contributing

This is a prototype for demonstration purposes. Contributions welcome via pull requests.

## 📝 License

MIT License — See LICENSE file for details.

## 🚦 Status

✅ **Prototype Ready** — Core functionality complete
- [x] Order lookup
- [x] Eligibility checking
- [x] Label generation
- [x] Refund processing
- [x] UI response mapping
- [x] Multi-LLM support

## 📧 Support

For issues, questions, or feature requests, open a GitHub issue or contact the maintainer.

---

**Built with ❤️ for autonomous customer service**
