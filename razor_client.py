import razorpay
import os
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Credentials (Use Env Vars in Production)
KEY_ID = os.getenv("RAZORPAY_KEY_ID", "rzp_test_ID")
KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET", "rzp_test_SECRET")

client = razorpay.Client(auth=(KEY_ID, KEY_SECRET))

def create_upi_link(amount, user_id):
    """
    Creates a Payment Link for the user.
    amount: Amount in Paise (e.g. 100 = 1 INR)
    """
    try:
        data = {
            "amount": amount,
            "currency": "INR",
            "accept_partial": False,
            "description": f"Payment for {user_id}",
            "customer": {
                "name": user_id,
                "email": f"{user_id}@example.com",
                "contact": "+919999999999"
            },
            "notify": {
                "sms": False,
                "email": False
            },
            "reminder_enable": False,
            "callback_url": "https://example.com/callback_url", # Ideally your success page
            "callback_method": "get"
        }
        payment_link = client.payment_link.create(data)
        return payment_link['short_url']
    except Exception as e:
        logger.error(f"Error creating link: {e}")
        return None

def capture_payment(payment_id, amount):
    """
    Captures an authorized payment.
    amount: Amount in Paise
    """
    try:
        # Note: Payment links usually auto-capture. 
        # But if using Orders/Standard Checkout with manual capture, this is needed.
        # For this demo, assuming manual capture flow or just verifying status.
        # Re-capturing an already captured payment throws error, so check first.
        
        # In a real webhook flow, 'payment.authorized' means we hold the money but haven't 'captured' (settled) it.
        # We can run checks and then capture.
        client.payment.capture(payment_id, amount)
        logger.info(f"Payment {payment_id} captured.")
        return True
    except Exception as e:
        logger.error(f"Error capturing payment: {e}")
        return False

def refund_payment(payment_id):
    """
    Refunds a payment immediately (used when fraud is detected).
    """
    try:
        client.payment.refund(payment_id, {
            "speed": "optimimum" # Instant refund if supported
        })
        logger.info(f"Payment {payment_id} REFUNDED due to Fraud Rule.")
        return True
    except Exception as e:
        logger.error(f"Error refunding payment: {e}")
        return False

def verify_signature(body, signature):
    """
    Verifies the webhook signature.
    """
    try:
        client.utility.verify_webhook_signature(body, signature, os.getenv("WEBHOOK_SECRET", "123456"))
        return True
    except Exception:
        return False
