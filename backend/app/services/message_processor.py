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
                "1. Record Sale\n"
                "Example: I sold 3 kurtas for 1500\n\n"
                "2. Check Stock\n"
                "Example: How many kurtas are available?\n\n"
                "3. View Products\n"
                "Example: Show all products\n\n"
                "4. Low Stock\n"
                "Example: Which products are low in stock?\n\n"
                "5. View Sales\n"
                "Example: Show today's sales\n\n"
                "6. Generate Bill"
            )
        }

    # Sales report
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
            "response": "Preparing today's sales summary."
        }

    # Low stock
    elif any(
        phrase in lower_message
        for phrase in [
            "low stock",
            "low-stock",
            "running out",
            "stock alert"
        ]
    ):

        return {
            "intent": "low_stock",
            "response": "Checking low-stock products."
        }

    # Show all products
    elif any(
        phrase in lower_message
        for phrase in [
            "show all products",
            "list all products",
            "view all products",
            "show products",
            "list products"
        ]
    ):

        return {
            "intent": "list_products",
            "response": "Fetching your products."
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
                "response": "Sale details identified."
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
    ) or lower_message.startswith("is ") or lower_message.startswith("how many"):

        product_name = re.sub(
            r"\b(how many|is|are|the|stock|of|available|in stock|"
            r"check|inventory|please|do we have|do i have)\b",
            " ",
            lower_message
        )

        product_name = re.sub(r"[?.,!]", " ", product_name)
        product_name = " ".join(product_name.split())

        return {
            "intent": "check_inventory",
            "data": {
                "product": product_name
            },
            "response": "Checking product availability."
        }

    # Billing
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

    # Unknown
    else:

        return {
            "intent": "unknown",
            "response": (
                "Sorry, I couldn't understand your request.\n\n"
                "Type HELP to see available commands."
            )
        }