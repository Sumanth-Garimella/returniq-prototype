import json
import anthropic
from tools import (
    lookup_order,
    check_return_eligibility,
    generate_return_label,
    initiate_refund,
    send_confirmation,
    escalate_to_human,
)

client = anthropic.Anthropic()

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
   - **Eligible, standard**: Generate label → Initiate refund → Send confirmation → Done.
   - **Eligible, high-value**: Escalate to specialist with full context.
   - **Not eligible**: Clearly explain why. Offer alternatives.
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
        "description": "Check if an order is eligible for return based on Walmart's return policy (90-day window, category rules, value thresholds).",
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


def run_agent(messages: list, on_tool_call=None) -> tuple[str, list]:
    """
    Run one turn of the ReturnIQ agent.

    Args:
        messages: Full conversation history (list of dicts with role/content)
        on_tool_call: Optional callback(tool_name, tool_input, tool_result) for UI updates

    Returns:
        (final_text_response, list_of_tool_calls_made)
    """
    tool_calls_log = []
    working_messages = list(messages)

    while True:
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=working_messages,
        )

        if response.stop_reason == "end_turn":
            text = "".join(
                block.text for block in response.content if hasattr(block, "text")
            )
            return text, tool_calls_log

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = execute_tool(block.name, block.input)
                tool_calls_log.append({
                    "tool": block.name,
                    "input": block.input,
                    "result": result,
                })
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(result),
                })
                if on_tool_call:
                    on_tool_call(block.name, block.input, result)

        working_messages.append({"role": "assistant", "content": response.content})
        working_messages.append({"role": "user", "content": tool_results})

        messages.clear()
        messages.extend(working_messages)
