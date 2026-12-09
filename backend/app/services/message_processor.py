import re


def extract_billing_details(message: str):

    lower_message = message.lower().strip()

    # Extract customer name
    customer_match = re.search(
        r"customer\s*:\s*([^\n,]+)",
        message,
        re.IGNORECASE
    )

    customer_name = (
        customer_match.group(1).strip()
        if customer_match else None
    )

    # Extract customer phone
    phone_match = re.search(
        r"(?:phone|mobile)\s*:\s*(\+?\d{10,15})",
        message,
        re.IGNORECASE
    )

    customer_phone = (
        phone_match.group(1).strip()
        if phone_match else None
    )

    # Extract discount
    discount_match = re.search(
        r"discount\s*:\s*₹?\s*(\d+(?:\.\d+)?)",
        message,
        re.IGNORECASE
    )

    discount = (
        float(discount_match.group(1))
        if discount_match else 0
    )

    # Remove customer details before extracting products
    product_text = re.sub(
        r"customer\s*:.*",
        "",
        message,
        flags=re.IGNORECASE
    )

    product_text = re.sub(
        r"(?:phone|mobile)\s*:\s*\+?\d{10,15}",
        "",
        product_text,
        flags=re.IGNORECASE
    )

    product_text = re.sub(
        r"discount\s*:\s*₹?\s*\d+(?:\.\d+)?",
        "",
        product_text,
        flags=re.IGNORECASE
    )

    # Remove billing commands
    product_text = re.sub(
        r"\b(generate|create|make|prepare)\s+(?:a\s+)?(?:bill|invoice)\b",
        "",
        product_text,
        flags=re.IGNORECASE
    )

    product_text = re.sub(
        r"\b(for|please)\b",
        "",
        product_text,
        flags=re.IGNORECASE
    )

    product_text = product_text.strip()

    # Extract multiple products and quantities
    item_pattern = (
        r"(\d+)\s+(.+?)"
        r"(?=\s+and\s+\d+\s+|,\s*\d+\s+|$)"
    )

    matches = re.finditer(
        item_pattern,
        product_text,
        re.IGNORECASE
    )

    items = []

    for match in matches:

        quantity = int(match.group(1))

        product_name = match.group(2).strip()

        product_name = product_name.strip(" ,.-")

        if quantity <= 0 or not product_name:
            continue

        items.append({
            "product_name": product_name,
            "quantity": quantity
        })

    if not items:

        return {
            "success": False,
            "message": (
                "I couldn't identify the products.\n\n"
                "Example:\n"
                "Generate bill for 2 kurtas and 1 mobile"
            )
        }

    return {
        "success": True,
        "data": {
            "customer_name": customer_name,
            "customer_phone": customer_phone,
            "items": items,
            "discount": discount
        }
    }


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
                "8. Generate Bill\n"
                "Example: Generate bill for 2 kurtas and 1 mobile"
            )
        }

    # 3. Billing
    elif any(
        phrase in lower_message
        for phrase in [
            "generate bill",
            "create bill",
            "make bill",
            "prepare bill",
            "generate invoice",
            "create invoice",
            "make invoice"
        ]
    ):

        billing_result = extract_billing_details(message)

        if not billing_result["success"]:

            return {
                "intent": "generate_bill",
                "response": billing_result["message"]
            }

        return {
            "intent": "generate_bill",
            "data": billing_result["data"],
            "response": "Billing details identified successfully."
        }

    # 4. Top-selling product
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

    # 5. Monthly sales report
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

    # 6. Today's sales report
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

    # 7. Low stock
        # 7. Multilingual Low-Stock Detection

    # English
    english_low_stock_words = [
        "low stock",
        "low-stock",
        "running out",
        "stock alert",
        "products running low",
        "which products are low"
    ]

    # Telugu
    telugu_low_stock_words = [
        "తక్కువ స్టాక్",
        "స్టాక్ తక్కువ",
        "స్టాక్ అయిపోయింది",
        "తక్కువగా ఉన్నాయి"
    ]

    # Hindi
    hindi_low_stock_words = [
        "कम स्टॉक",
        "स्टॉक कम",
        "स्टॉक खत्म",
        "कम बचा है",
        "कम बचे हैं"
    ]

    if (
        any(word in lower_message for word in english_low_stock_words)
        or any(word in message for word in telugu_low_stock_words)
        or any(word in message for word in hindi_low_stock_words)
    ):

        return {
            "intent": "low_stock",
            "response": "Checking low-stock products."
        }

    # 8. Show all products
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

    # 9. Sale detection - Telugu, Hindi and English

    # Telugu sale detection
    telugu_sale = re.search(
        r"(\d[\d,]*)\s*కి\s*(\d+)\s*([\u0C00-\u0C7F]+)\s*(?:అమ్మాను|అమ్మాము|అమ్మాడు|అమ్మింది|అమ్మారు)",
        message
    )

    if telugu_sale:

        amount = float(
            telugu_sale.group(1).replace(",", "")
        )

        quantity = int(telugu_sale.group(2))

        product = telugu_sale.group(3)

        telugu_products = {
            "కుర్తాలు": "kurta",
            "కుర్తా": "kurta",
            "కుర్తాలను": "kurta",
            "చొక్కాలు": "shirt",
            "చొక్కా": "shirt",
            "మొబైల్స్": "mobile",
            "మొబైల్": "mobile"
        }

        product = telugu_products.get(product, product)

        return {
            "intent": "record_sale",
            "data": {
                "product": product,
                "quantity": quantity,
                "total_amount": amount
            },
            "response": "Sale details identified successfully."
        }

    # Hindi sale detection
    hindi_sale = re.search(
        r"(\d[\d,]*)\s*में\s*(\d+)\s*([\u0900-\u097F]+)\s*(?:बेचे|बेची|बेचा|बेचें)",
        message
    )

    if hindi_sale:

        amount = float(
            hindi_sale.group(1).replace(",", "")
        )

        quantity = int(hindi_sale.group(2))

        product = hindi_sale.group(3)

        hindi_products = {
            "कुर्ते": "kurta",
            "कुर्ता": "kurta",
            "कुर्तों": "kurta",
            "शर्ट": "shirt",
            "मोबाइल": "mobile"
        }

        product = hindi_products.get(product, product)

        return {
            "intent": "record_sale",
            "data": {
                "product": product,
                "quantity": quantity,
                "total_amount": amount
            },
            "response": "Sale details identified successfully."
        }

    # English sale detection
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

            # Normalize common English product names
            product_names = {
                "kurtas": "kurta",
                "shirts": "shirt",
                "mobiles": "mobile"
            }

            product = product_names.get(product, product)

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

    # 10. Inventory detection
       # 10. Multilingual Inventory Detection

    # Telugu inventory detection
    telugu_inventory_words = [
        "ఎన్ని",
        "స్టాక్",
        "అందుబాటులో",
        "ఉన్నాయా",
        "ఉన్నాయి"
    ]

    telugu_products = {
        "కుర్తాలు": "kurta",
        "కుర్తాల": "kurta",
        "కుర్తా": "kurta",
        "చొక్కాలు": "shirt",
        "చొక్కాల": "shirt",
        "చొక్కా": "shirt",
        "మొబైల్స్": "mobile",
        "మొబైల్": "mobile"
    }

    # Hindi inventory detection
    hindi_inventory_words = [
        "कितने",
        "कितनी",
        "स्टॉक",
        "उपलब्ध",
        "मौजूद",
        "हैं",
        "है"
    ]

    hindi_products = {
        "कुर्ते": "kurta",
        "कुर्तों": "kurta",
        "कुर्ता": "kurta",
        "शर्ट": "shirt",
        "मोबाइल": "mobile"
    }

    # Check Telugu inventory questions
    if (
        any(word in message for word in telugu_inventory_words)
        and any(product in message for product in telugu_products)
    ):

        product_name = next(
            product
            for product in telugu_products
            if product in message
        )

        return {
            "intent": "check_inventory",
            "data": {
                "product": telugu_products[product_name]
            },
            "response": "Checking product availability."
        }

    # Check Hindi inventory questions
    elif (
        any(word in message for word in hindi_inventory_words)
        and any(product in message for product in hindi_products)
    ):

        product_name = next(
            product
            for product in hindi_products
            if product in message
        )

        return {
            "intent": "check_inventory",
            "data": {
                "product": hindi_products[product_name]
            },
            "response": "Checking product availability."
        }

    # Existing English inventory detection
        # 10. Multilingual Inventory Detection

    # Telugu inventory detection
    telugu_inventory_words = [
        "ఎన్ని",
        "స్టాక్",
        "అందుబాటులో",
        "ఉన్నాయా",
        "ఉన్నాయి"
    ]

    telugu_products = {
        "కుర్తాలు": "kurta",
        "కుర్తాల": "kurta",
        "కుర్తా": "kurta",
        "చొక్కాలు": "shirt",
        "చొక్కాల": "shirt",
        "చొక్కా": "shirt",
        "మొబైల్స్": "mobile",
        "మొబైల్": "mobile"
    }

    # Hindi inventory detection
    hindi_inventory_words = [
        "कितने",
        "कितनी",
        "स्टॉक",
        "उपलब्ध",
        "मौजूद",
        "हैं",
        "है"
    ]

    hindi_products = {
        "कुर्ते": "kurta",
        "कुर्तों": "kurta",
        "कुर्ता": "kurta",
        "शर्ट": "shirt",
        "मोबाइल": "mobile"
    }

    # Check Telugu inventory questions
    if (
        any(word in message for word in telugu_inventory_words)
        and any(product in message for product in telugu_products)
    ):

        product_name = next(
            product
            for product in telugu_products
            if product in message
        )

        return {
            "intent": "check_inventory",
            "data": {
                "product": telugu_products[product_name]
            },
            "response": "Checking product availability."
        }

    # Check Hindi inventory questions
    elif (
        any(word in message for word in hindi_inventory_words)
        and any(product in message for product in hindi_products)
    ):

        product_name = next(
            product
            for product in hindi_products
            if product in message
        )

        return {
            "intent": "check_inventory",
            "data": {
                "product": hindi_products[product_name]
            },
            "response": "Checking product availability."
        }
    # Existing English inventory detection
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