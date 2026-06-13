import json
import random
import string
from datetime import datetime, timedelta
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

with open(DATA_DIR / "orders.json") as f:
    ORDERS_DB = json.load(f)

with open(DATA_DIR / "policy.json") as f:
    POLICY = json.load(f)


def lookup_order(order_id: str, customer_email: str = None) -> dict:
    order_id = order_id.upper().strip()
    order = ORDERS_DB.get(order_id)
    if not order:
        return {
            "found": False,
            "error": f"Order {order_id} not found. Please check the order number and try again."
        }
    result = {
        "found": True,
        "order_id": order["order_id"],
        "customer_name": order["customer_name"],
        "customer_email": order["customer_email"],
        "item": order["item"],
        "category": order["category"],
        "price": order["price"],
        "delivery_date": order["delivery_date"],
        "payment_method": order["payment_method"],
    }
    if customer_email and customer_email.lower() != order["customer_email"].lower():
        result["email_mismatch_warning"] = "Email provided does not match our records, but proceeding for demo."
    return result


def check_return_eligibility(order_id: str, reason: str) -> dict:
    order_id = order_id.upper().strip()
    order = ORDERS_DB.get(order_id)
    if not order:
        return {"eligible": False, "reason": f"Order {order_id} not found."}

    if order.get("non_returnable"):
        return {
            "eligible": False,
            "reason": f"Items in the '{order['category']}' category are non-returnable per Walmart policy due to safety regulations.",
            "alternatives": ["Store credit for future eligible purchases", "Contact manufacturer for warranty claim"]
        }

    delivery_date = datetime.strptime(order["delivery_date"], "%Y-%m-%d")
    days_since = (datetime.now() - delivery_date).days

    if days_since > POLICY["return_window_days"]:
        return {
            "eligible": False,
            "reason": f"Return window has expired. This item was delivered {days_since} days ago (max {POLICY['return_window_days']} days).",
            "alternatives": ["Contact manufacturer for warranty", "Walmart Resale program for eligible items"]
        }

    if order["price"] > POLICY["high_value_threshold"]:
        return {
            "eligible": True,
            "requires_escalation": True,
            "reason": f"High-value item (${order['price']:.2f}) requires specialist review for fraud prevention.",
            "days_remaining": POLICY["return_window_days"] - days_since,
            "refund_amount": order["price"],
            "payment_method": order["payment_method"]
        }

    return {
        "eligible": True,
        "requires_escalation": False,
        "days_remaining": POLICY["return_window_days"] - days_since,
        "refund_amount": order["price"],
        "payment_method": order["payment_method"],
        "reason_accepted": reason
    }


def generate_return_label(order_id: str, carrier: str = "FedEx") -> dict:
    order_id = order_id.upper().strip()
    if carrier not in POLICY["carriers"]:
        carrier = "FedEx"

    tracking = "".join(random.choices(string.digits, k=12))
    label_id = "".join(random.choices(string.ascii_uppercase + string.digits, k=8))

    return {
        "success": True,
        "label_id": label_id,
        "tracking_number": tracking,
        "carrier": carrier,
        "label_url": f"https://returns.walmart.com/label/{order_id}-{label_id}",
        "qr_code": f"https://returns.walmart.com/qr/{label_id}",
        "drop_off_instructions": f"Drop off at any {carrier} location. No box needed — just bring the item with this label!",
        "label_expires": (datetime.now() + timedelta(days=30)).strftime("%B %d, %Y"),
        "find_dropoff": f"https://www.{carrier.lower()}.com/locate"
    }


def initiate_refund(order_id: str, amount: float, payment_method: str) -> dict:
    order_id = order_id.upper().strip()
    refund_id = "RTN-" + "".join(random.choices(string.digits, k=6))

    return {
        "success": True,
        "refund_id": refund_id,
        "order_id": order_id,
        "amount": round(amount, 2),
        "payment_method": payment_method,
        "status": "initiated",
        "eta": "3–5 business days",
        "confirmation_message": f"Refund of ${amount:.2f} has been initiated to {payment_method}."
    }


def send_confirmation(order_id: str, email: str, label_url: str = None, refund_id: str = None) -> dict:
    order_id = order_id.upper().strip()
    details = []
    if label_url:
        details.append(f"Return label: {label_url}")
    if refund_id:
        details.append(f"Refund ID: {refund_id} (3–5 business days)")

    return {
        "success": True,
        "status": "sent",
        "recipient": email,
        "subject": f"Your Return for Order {order_id} is Confirmed",
        "details_included": details,
        "message": f"Confirmation email sent to {email} with your return label and refund details."
    }


def escalate_to_human(order_id: str, reason: str) -> dict:
    order_id = order_id.upper().strip()
    ticket_id = "ESC-" + "".join(random.choices(string.digits, k=6))

    return {
        "success": True,
        "ticket_id": ticket_id,
        "order_id": order_id,
        "reason": reason,
        "status": "escalated",
        "estimated_response": "Within 24 hours",
        "message": f"Your case has been escalated to our specialist team. Ticket #{ticket_id}. A specialist will contact you within 24 hours via email."
    }
