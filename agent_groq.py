import ast
import json
import os
import re
import requests
from tools import (
    lookup_order,
    check_return_eligibility,
    generate_return_label,
    initiate_refund,
    send_confirmation,
    escalate_to_human,
)

API_URL = os.environ.get(
    "GROQ_API_URL",
    "https://api.groq.com/openai/v1/chat/completions"
)
MODEL_NAME = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
API_KEY = os.environ.get("GROQ_API_KEY", "")

SYSTEM_PROMPT = """You are ReturnIQ, Walmart's intelligent autonomous returns assistant. You handle return requests end-to-end — eligibility check, label generation, and refund initiation — without needing a human agent.

## Your Personality
- Friendly, efficient, and empathetic. Customers want this done fast.
- Be transparent: briefly tell the customer what you're doing at each step.
- Never ask for information you can look up yourself.
- Keep messages concise — 2-4 sentences max per turn.

## Your Flow
1. Get the order number from the customer (ask if not provided).
2. Look up the order immediately.
3. Ask for the return reason if not provided.
4. Check eligibility.
5. Based on result:
   - Eligible, standard: Generate label → Initiate refund → Send confirmation → Done.
   - Eligible, high-value: Escalate to specialist with full context.
   - Not eligible: Clearly explain why. Offer alternatives.
6. Always end with a summary of what was done.

## Rules
- Never make up order details. Always use the lookup_order tool first.
- Complete the full return in one conversation — don't stop halfway.
- For high-value items (>$500), always escalate after confirming eligibility.
- If a customer seems upset, acknowledge it briefly before proceeding.
- Format confirmations clearly: use line breaks and emoji sparingly for readability.
"""

TOOLS = [
    {
        "name": "lookup_order",
        "description": "Look up order details from Walmart's OMS by order ID. Always call this first before any other tool.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "Order ID, e.g. WM-001 or WM-441892"
                },
                "customer_email": {
                    "type": "string",
                    "description": "Optional customer email for identity verification"
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "name": "check_return_eligibility",
        "description": "Check if an order is eligible for return based on Walmart's return policy.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "reason": {
                    "type": "string",
                    "description": "Return reason: changed_mind | defective | wrong_item | damaged_shipping | not_as_described"
                }
            },
            "required": ["order_id", "reason"]
        }
    },
    {
        "name": "generate_return_label",
        "description": "Generate a prepaid return shipping label for an eligible return.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "carrier": {
                    "type": "string",
                    "enum": ["FedEx", "UPS", "USPS"],
                    "description": "Preferred shipping carrier. Default: FedEx"
                }
            },
            "required": ["order_id"]
        }
    },
    {
        "name": "initiate_refund",
        "description": "Initiate a refund to the customer's original payment method.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "amount": {
                    "type": "number",
                    "description": "Refund amount in USD"
                },
                "payment_method": {
                    "type": "string",
                    "description": "Original payment method from the order, e.g. 'Visa ending in 4291'"
                }
            },
            "required": ["order_id", "amount", "payment_method"]
        }
    },
    {
        "name": "send_confirmation",
        "description": "Send return confirmation email with label link and refund details to the customer.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "email": {"type": "string"},
                "label_url": {
                    "type": "string",
                    "description": "Return label URL from generate_return_label"
                },
                "refund_id": {
                    "type": "string",
                    "description": "Refund ID from initiate_refund"
                }
            },
            "required": ["order_id", "email"]
        }
    },
    {
        "name": "escalate_to_human",
        "description": "Escalate the case to a human specialist. Use for high-value items or complex situations.",
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {"type": "string"},
                "reason": {
                    "type": "string",
                    "description": "Clear reason for escalation"
                }
            },
            "required": ["order_id", "reason"]
        }
    }
]

TOOL_MAP = {
    "lookup_order": lookup_order,
    "check_return_eligibility": check_return_eligibility,
    "generate_return_label": generate_return_label,
    "initiate_refund": initiate_refund,
    "send_confirmation": send_confirmation,
    "escalate_to_human": escalate_to_human,
}


def execute_tool(name: str, inputs: dict) -> dict:
    fn = TOOL_MAP.get(name)
    if fn:
        return fn(**inputs)
    return {"error": f"Unknown tool: {name}"}


def _tool_descriptions() -> str:
    lines = []
    for tool in TOOLS:
        lines.append(f"{tool['name']}: {tool['description']}")
        props = tool['input_schema']['properties']
        for prop_name, prop_schema in props.items():
            lines.append(f"  - {prop_name}: {prop_schema.get('description', '')}")
    return "\n".join(lines)


def _build_system_prompt() -> str:
    instruction = """
Respond using only one valid JSON object. Depending on what you want to do, return exactly one of these objects:
- {"tool": "lookup_order", "input": {...}}
- {"tool": "check_return_eligibility", "input": {...}}
- {"tool": "generate_return_label", "input": {...}}
- {"tool": "initiate_refund", "input": {...}}
- {"tool": "send_confirmation", "input": {...}}
- {"tool": "escalate_to_human", "input": {...}}
- {"tool": null, "response": "Final user-facing response here"}

If you choose a tool, do not include any direct customer-facing response yet. If this is the final response, set tool to null and include a clear answer in "response".
"""

    return (
        SYSTEM_PROMPT
        + "\n\nAvailable tools:\n"
        + _tool_descriptions()
        + "\n\n"
        + instruction
    )


def _build_messages(messages: list) -> list[dict]:
    chat = [{"role": "system", "content": _build_system_prompt()}]
    for msg in messages:
        role = "user" if msg["role"] == "user" else "assistant"
        chat.append({"role": role, "content": msg["content"]})
    return chat


def _gather_text(node):
    if isinstance(node, str):
        return node
    if isinstance(node, dict):
        if "text" in node and isinstance(node["text"], str):
            return node["text"]
        for value in node.values():
            extracted = _gather_text(value)
            if extracted:
                return extracted
    if isinstance(node, list):
        for item in node:
            extracted = _gather_text(item)
            if extracted:
                return extracted
    return ""


def _extract_text(response_json: dict) -> str:
    if not isinstance(response_json, dict):
        return ""

    text = _gather_text(response_json.get("output", []))
    if text:
        return text
    text = _gather_text(response_json)
    return text or ""


def _extract_json(text: str) -> dict:
    text = text.strip()
    if not text:
        return {}

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        candidate = match.group(0)
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            try:
                return ast.literal_eval(candidate)
            except Exception:
                pass

    try:
        return ast.literal_eval(text)
    except Exception:
        return {}


def run_agent(messages: list, on_tool_call=None) -> tuple[str, list]:
    """
    Run the Groq-powered ReturnIQ agent.

    Args:
        messages: Full conversation history (list of dicts with role/content)
        on_tool_call: Optional callback(tool_name, tool_input, tool_result)

    Returns:
        (final_text_response, list_of_tool_calls_made)
    """
    if not API_KEY:
        raise RuntimeError("GROQ_API_KEY is required for the Groq agent.")

    tool_calls = []
    working_messages = list(messages)
    max_iterations = 10
    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        messages_payload = _build_messages(working_messages)
        response = requests.post(
            API_URL,
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": MODEL_NAME,
                "messages": messages_payload,
                "temperature": 0.0,
                "max_tokens": 1024,
            },
            timeout=60,
        )
        if response.status_code == 404:
            raise RuntimeError(
                f"Groq API endpoint not found (404). Verify GROQ_API_URL and the Groq service path."
            )
        response.raise_for_status()
        result_json = response.json()

        if isinstance(result_json, dict) and result_json.get("error"):
            raise RuntimeError(f"Groq API error: {result_json['error']}")

        choice = None
        if isinstance(result_json.get("choices"), list) and result_json["choices"]:
            choice = result_json["choices"][0]

        if choice is not None:
            message_obj = choice.get("message") or {}
            text = message_obj.get("content", "")
        else:
            text = _extract_text(result_json)

        # If response is empty, retry once
        if not text.strip():
            if iteration < max_iterations - 1:
                continue
            else:
                text = "I processed your request but encountered an issue generating a response. Please try again."

        parsed = _extract_json(text)

        if not parsed or "tool" not in parsed:
            final_text = text.strip() or json.dumps(result_json, indent=2)
            working_messages.append({"role": "assistant", "content": final_text})
            messages.append({"role": "assistant", "content": final_text})
            return final_text, tool_calls

        tool_name = parsed.get("tool")
        if tool_name is None:
            final_text = parsed.get("response", text).strip()
            working_messages.append({"role": "assistant", "content": final_text})
            messages.append({"role": "assistant", "content": final_text})
            return final_text, tool_calls

        tool_input = parsed.get("input", {}) or {}
        result = execute_tool(tool_name, tool_input)
        tool_calls.append({"tool": tool_name, "input": tool_input, "result": result})
        if on_tool_call:
            on_tool_call(tool_name, tool_input, result)

        working_messages.append({"role": "assistant", "content": json.dumps({"tool": tool_name, "input": tool_input})})
        working_messages.append({"role": "assistant", "content": f"Tool result: {json.dumps(result)}"})

    # Fallback if max iterations reached
    if tool_calls:
        summary_text = (
            "I completed the requested return steps. "
            "Please review the returned label and refund details shown above."
        )
        messages.append({"role": "assistant", "content": summary_text})
        return summary_text, tool_calls

    fallback_text = "I encountered an issue completing your request. Please try again."
    messages.append({"role": "assistant", "content": fallback_text})
    return fallback_text, tool_calls
