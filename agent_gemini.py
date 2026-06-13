import json
import os
import google.generativeai as genai
from tools import (
    lookup_order,
    check_return_eligibility,
    generate_return_label,
    initiate_refund,
    send_confirmation,
    escalate_to_human,
)

genai.configure(api_key=os.environ.get("GEMINI_API_KEY", ""))
SYSTEM_PROMPT = """You are ReturnIQ, Walmart's intelligent autonomous returns assistant. You handle return requests end-to-end — eligibility check, label generation, and refund initiation — without needing a human agent.

Your personality:
- Friendly, efficient, and empathetic. Customers want this done fast.
- Be transparent: briefly tell the customer what you're doing at each step.
- Never ask for information you can look up yourself.
- Keep messages concise — 2-4 sentences max per turn.

Your flow:
1. Get the order number from the customer (ask if not provided).
2. Look up the order immediately using lookup_order.
3. Ask for the return reason if not provided.
4. Check eligibility using check_return_eligibility.
5. Based on result:
   - Eligible, standard: Generate label → Initiate refund → Send confirmation → Done.
   - Eligible, high-value: Escalate to specialist with full context.
   - Not eligible: Clearly explain why. Offer alternatives.
6. Always end with a summary of what was done.

Rules:
- Never make up order details. Always use the lookup_order tool first.
- Complete the full return in one conversation — don't stop halfway.
- For high-value items (requires_escalation: true), always escalate.
"""

TOOLS_SCHEMA = [
    {
        "function_declarations": [
            {
                "name": "lookup_order",
                "description": "Look up order details from Walmart's OMS by order ID. Always call this first.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {
                            "type": "STRING",
                            "description": "Order ID, e.g. WM-001"
                        },
                        "customer_email": {
                            "type": "STRING",
                            "description": "Optional customer email for verification"
                        }
                    },
                    "required": ["order_id"]
                }
            },
            {
                "name": "check_return_eligibility",
                "description": "Check if an order is eligible for return based on Walmart's policy.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {"type": "STRING"},
                        "reason": {
                            "type": "STRING",
                            "description": "Return reason: changed_mind | defective | wrong_item | damaged_shipping | not_as_described"
                        }
                    },
                    "required": ["order_id", "reason"]
                }
            },
            {
                "name": "generate_return_label",
                "description": "Generate a prepaid return shipping label for an eligible return.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {"type": "STRING"},
                        "carrier": {
                            "type": "STRING",
                            "description": "Carrier: FedEx, UPS, or USPS. Default: FedEx"
                        }
                    },
                    "required": ["order_id"]
                }
            },
            {
                "name": "initiate_refund",
                "description": "Initiate a refund to the customer's original payment method.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {"type": "STRING"},
                        "amount": {
                            "type": "NUMBER",
                            "description": "Refund amount in USD"
                        },
                        "payment_method": {
                            "type": "STRING",
                            "description": "Original payment method, e.g. Visa ending in 4291"
                        }
                    },
                    "required": ["order_id", "amount", "payment_method"]
                }
            },
            {
                "name": "send_confirmation",
                "description": "Send return confirmation email with label and refund details.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {"type": "STRING"},
                        "email": {"type": "STRING"},
                        "label_url": {"type": "STRING"},
                        "refund_id": {"type": "STRING"}
                    },
                    "required": ["order_id", "email"]
                }
            },
            {
                "name": "escalate_to_human",
                "description": "Escalate to a human specialist for high-value or complex cases.",
                "parameters": {
                    "type": "OBJECT",
                    "properties": {
                        "order_id": {"type": "STRING"},
                        "reason": {"type": "STRING"}
                    },
                    "required": ["order_id", "reason"]
                }
            }
        ]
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
    Gemini version of run_agent — same interface as agent.py.

    Args:
        messages: Full conversation history [{role, content}]
        on_tool_call: Optional callback(name, inputs, result)

    Returns:
        (final_text, tool_calls_log)
    """
    model = genai.GenerativeModel(
        model_name="gemini-2.0-flash",
        tools=TOOLS_SCHEMA,
        system_instruction=SYSTEM_PROMPT,
    )

    # Rebuild Gemini history from text messages (all except last user message)
    gemini_history = []
    for msg in messages[:-1]:
        role = "user" if msg["role"] == "user" else "model"
        gemini_history.append({"role": role, "parts": [msg["content"]]})

    chat = model.start_chat(history=gemini_history)

    # Send the latest user message
    latest_message = messages[-1]["content"]
    response = chat.send_message(latest_message)

    tool_calls_log = []

    # Tool calling loop
    while True:
        function_calls = [
            part.function_call
            for part in response.candidates[0].content.parts
            if hasattr(part, "function_call") and part.function_call.name
        ]

        if not function_calls:
            break

        # Execute all function calls in this turn
        fn_responses = []
        for fc in function_calls:
            fn_name = fc.name
            fn_args = dict(fc.args)
            result = execute_tool(fn_name, fn_args)

            tool_calls_log.append({"tool": fn_name, "input": fn_args, "result": result})
            if on_tool_call:
                on_tool_call(fn_name, fn_args, result)

            fn_responses.append(
                genai.protos.Part(
                    function_response=genai.protos.FunctionResponse(
                        name=fn_name,
                        response={"result": json.dumps(result)},
                    )
                )
            )

        response = chat.send_message(
            genai.protos.Content(parts=fn_responses)
        )

    # Extract final text
    text = "".join(
        part.text
        for part in response.candidates[0].content.parts
        if hasattr(part, "text")
    )

    # Sync messages list so app.py stays consistent
    messages.append({"role": "assistant", "content": text})

    return text, tool_calls_log
