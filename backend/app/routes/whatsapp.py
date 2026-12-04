from fastapi import APIRouter, Form
from fastapi.responses import Response
from twilio.twiml.messaging_response import MessagingResponse

router = APIRouter(
    prefix="/whatsapp",
    tags=["WhatsApp"]
)


@router.post("/webhook")
async def whatsapp_webhook(
    Body: str = Form(""),
    From: str = Form("")
):

    try:
        incoming_message = Body.strip().lower()

        print("WhatsApp Message:", incoming_message)
        print("Sender:", From)

        response = MessagingResponse()

        if incoming_message in ["hello", "hi", "hey"]:

            response.message(
                "Welcome! I am your AI Shopkeeper Assistant. "
                "How can I help you?"
            )

        else:

            response.message(
                "Thank you for contacting AI Shopkeeper Assistant! "
                "Your message has been received."
            )

        return Response(
            content=str(response),
            media_type="application/xml"
        )

    except Exception as e:

        print("WhatsApp Webhook Error:", str(e))

        return Response(
            content="Internal Server Error",
            status_code=500
        )