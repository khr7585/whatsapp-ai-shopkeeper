import re


def process_message(message: str):

    message = message.strip()
    lower_message = message.lower()

    # 1. Greeting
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

    # 2. Help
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
                "5. Today's Sales\n"
                "Example: Show today's sales\n\n"
                "6. Monthly Sales\n"
                "Example: Show monthly sales\n\n"
                "7. Top Selling Product\n"
                "Example: Which product sold the most?\n\n"
                "8. Generate Bill"
            )
        }

    # 3. Top-selling product
    elif any(
        phrase in lower_message
        for phrase in [
            "which product sold the most",
            "top selling product",
            "best selling product",
            "most sold product",
            "top-selling product"
        ]
    ):

        return {
            "intent": "top_selling_product",
            "response": "Fetching your top-selling product."
        }

    # 4. Monthly sales report
    elif any(
        phrase in lower_message
        for phrase in [
            "monthly sales",
            "sales this month",
            "show monthly report",
            "monthly report",
            "this month's sales",
            "this months sales"
        ]
    ):

        return {
            "intent": "monthly_sales",
            "response": "Preparing your monthly sales report."
        }

    # 5. Today's sales report
    elif any(
        phrase in lower_message
        for phrase in [
            "today's sales",
            "sales today",
            "show sales",
            "sales report",
            "today sales",
            "view sales",
            "how much did i earn today",
            "how much i earned today",
            "earnings today",
            "today revenue",
            "how many sales today"
        ]
    ):

        return {
            "intent": "today_sales",
            "response": "Preparing today's sales report."
        }

    # 6. Low stock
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

    # 7. Show all products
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

    # 8. Sale detection
    elif any(
        word in lower_message
        for word in ["sold", "sale"]
    ):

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

    # 9. Inventory detection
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

    # 10. Billing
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

    # 11. Thanks
    elif any(
        phrase in lower_message
        for phrase in ["thanks", "thank you"]
    ):

        return {
            "intent": "thanks",
            "response": "You're welcome! Let me know if you need any help."
        }

    # 12. Unknown
    else:

        return {
            "intent": "unknown",
            "response": (
                "Sorry, I couldn't understand your request.\n\n"
                "Type HELP to see available commands."
            )
        }