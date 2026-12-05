import re


def process_message(message: str):

    message = message.strip()
    lower_message = message.lower()

    # Greeting
    if lower_message in ["hello", "hi", "hey", "hii"]:

        return {
            "intent": "greeting",
            "response": (
                "Welcome to AI Shopkeeper Assistant!\n\n"
                "How can I help you today?\n\n"
                "1. Record Sale\n"
                "2. Check Stock\n"
                "3. View Products\n"
                "4. Today's Sales\n"
                "5. Generate Bill"
            )
        }

    # Help
    elif lower_message == "help":

        return {
            "intent": "help",
            "response": (
                "Available Commands:\n\n"
                "1. Record a sale\n"
                "Example: I sold 3 kurtas for 1500\n\n"
                "2. Check stock\n"
                "Example: How many shirts are available?\n\n"
                "3. View sales\n"
                "Example: Show today's sales\n\n"
                "4. Generate bill"
            )
        }

    # Sales report detection
    elif any(
        phrase in lower_message
        for phrase in [
            "today's sales",
            "sales today",
            "show sales",
            "sales report",
            "today sales",
            "view sales"
        ]
    ):

        return {
            "intent": "sales_report",
            "response": (
                "Sales report request detected!\n"
                "Preparing today's sales summary."
            )
        }

    # Sale detection
    elif any(word in lower_message for word in ["sold", "sale"]):

        quantity_match = re.search(
            r"(\d+)\s+([a-zA-Z]+)",
            lower_message
        )

        amount_match = re.search(
            r"(?:for|at|total)\s*₹?\s*(\d+(?:\.\d+)?)",
            lower_message
        )

        if quantity_match and amount_match:

            quantity = int(quantity_match.group(1))
            product = quantity_match.group(2)
            amount = float(amount_match.group(1))

            return {
                "intent": "record_sale",
                "data": {
                    "product": product,
                    "quantity": quantity,
                    "total_amount": amount
                },
                "response": (
                    "Sale details identified!\n\n"
                    f"Product: {product}\n"
                    f"Quantity: {quantity}\n"
                    f"Total Amount: ₹{amount:.2f}\n\n"
                    "Ready for sale recording."
                )
            }

        return {
            "intent": "record_sale",
            "response": (
                "Please provide sale details clearly.\n\n"
                "Example: I sold 3 kurtas for 1500"
            )
        }

    # Inventory detection
    elif any(
        word in lower_message
        for word in ["stock", "available", "inventory"]
    ):

        return {
            "intent": "check_inventory",
            "response": (
                "Inventory request detected!\n"
                "Please specify the product name.\n\n"
                "Example: How many shirts are available?"
            )
        }

    # Billing detection
    elif any(
        word in lower_message
        for word in ["bill", "invoice"]
    ):

        return {
            "intent": "generate_bill",
            "response": (
                "Billing request detected!\n"
                "Please provide customer and product details."
            )
        }

    # Thanks
    elif any(
        phrase in lower_message
        for phrase in ["thanks", "thank you"]
    ):

        return {
            "intent": "thanks",
            "response": "You're welcome! Let me know if you need any help."
        }

    # Unknown message
    else:

        return {
            "intent": "unknown",
            "response": (
                "Sorry, I couldn't understand your request.\n\n"
                "Type HELP to see available commands."
            )
        }