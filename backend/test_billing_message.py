from app.services.message_processor import process_message


message = """
Generate bill for 2 kurtas and 1 mobile

Customer: Ravi
Phone: 9876543210
"""

result = process_message(message)

print("\n========== BILLING MESSAGE TEST ==========")

print("Intent:", result["intent"])

if "data" in result:

    print("\nCustomer:", result["data"]["customer_name"])

    print("Phone:", result["data"]["customer_phone"])

    print("\nProducts:")

    for item in result["data"]["items"]:

        print(
            item["product_name"],
            "- Quantity:",
            item["quantity"]
        )

    print("\nDiscount:", result["data"]["discount"])

else:

    print(result["response"])

print("==========================================")