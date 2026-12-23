# WhatsApp AI Shopkeeper

Run a small shop from WhatsApp. Shopkeepers can record sales, check stock and create bills by message in English, Telugu or Hindi, with a web dashboard for everything else.

**Live demo:** https://whatsapp-ai-shopkeeper-frontend.onrender.com

## Features

### WhatsApp assistant

- Record sales, with the amount checked against the product price
- Check stock, list products and find low-stock items
- View today’s sales, monthly sales and the top-selling product
- Generate multi-item bills with discounts
- Use OpenAI to understand and reply in English, Telugu or Hindi, with a rule-based fallback for common phrases

### Web dashboard

- Inventory, sales and billing management
- Sales reports with charts
- PDF invoices
- WhatsApp delivery status tracking
- Shop profile and password settings

## Example messages

| Task                   | Message                                   |
| ---------------------- | ----------------------------------------- |
| Record a sale          | `I sold 3 kurtas for 1500`                |
| Record a sale (Telugu) | `నేను 3 కుర్తాలు 1500 కి అమ్మాను`         |
| Record a sale (Hindi)  | `मैंने 3 कुर्ते 1500 में बेचे`            |
| Check stock            | `How many kurtas are available?`          |
| Sales report           | `Show today's sales`                      |
| Create a bill          | `Generate bill for 2 kurtas and 1 mobile` |
| See all commands       | `help`                                    |

## Architecture

```mermaid
flowchart LR
    S[Shopkeeper on WhatsApp] <--> T[Twilio]
    T <--> A[FastAPI]
    W[React dashboard] <--> A
    A --> M[(MongoDB)]
    A --> O[OpenAI]
```

## Tech stack

| Layer     | Technology                                    |
| --------- | --------------------------------------------- |
| Frontend  | React 19, Vite, React Router, Axios, Recharts |
| Backend   | Python, FastAPI                               |
| Database  | MongoDB (PyMongo)                             |
| Messaging | Twilio WhatsApp API                           |
| AI        | OpenAI (`gpt-4o-mini` by default)             |
| Invoices  | ReportLab                                     |
| Auth      | JWT, bcrypt                                   |

## Getting started

### Prerequisites

- Python 3.10+
- Node.js 20.19+ or 22.12+
- MongoDB running as a replica set, such as MongoDB Atlas (billing and sales use transactions)
- A Twilio account with WhatsApp access
- An OpenAI API key (optional)
- A tunnel such as ngrok for local webhooks

### 1. Clone

```bash
git clone https://github.com/khr7585/whatsapp-ai-shopkeeper.git
cd whatsapp-ai-shopkeeper
```

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:

```env
MONGODB_URL=mongodb+srv://user:password@cluster.mongodb.net/
JWT_SECRET_KEY=replace_with_a_long_random_string
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

OPENAI_API_KEY=
OPENAI_MODEL=gpt-4o-mini

TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_WHATSAPP_NUMBER=
TWILIO_CONTENT_SID=
PUBLIC_BASE_URL=https://your-tunnel.ngrok-free.app
```

```bash
uvicorn app.main:app --reload
```

The API runs at `http://127.0.0.1:8000`, with interactive docs at `/docs`.

### 3. Frontend

In a second terminal, from the project root:

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. To use another API address, set `VITE_API_URL` in `frontend/.env`.

### 4. Connect WhatsApp

1. Start a tunnel with `ngrok http 8000` and set `PUBLIC_BASE_URL` to its HTTPS address. Restart the backend.
2. In the Twilio console, set the incoming message webhook to `<PUBLIC_BASE_URL>/whatsapp/webhook` (POST).
3. Register in the dashboard.
4. Link your number: in `/docs`, log in with `POST /auth/login`, paste the token into **Authorize**, then call `POST /auth/link-whatsapp` with a number such as `+919876543210`.

If you deploy behind a reverse proxy, make sure Uvicorn trusts its forwarded headers. Otherwise Twilio signature checks can fail.

## API overview

All routes need a bearer token except register, login, health checks, Twilio webhooks and temporary invoice links.

| Prefix              | Purpose                                    |
| ------------------- | ------------------------------------------ |
| `/auth`             | Register, log in, profile, link WhatsApp   |
| `/products`         | Inventory and low stock                    |
| `/sales`            | Record and view sales                      |
| `/billing`          | Bills, PDFs, WhatsApp delivery             |
| `/reports`          | Summary, top products, low stock, payments |
| `/settings`         | Profile, preferences, password             |
| `/whatsapp/webhook` | Incoming messages                          |

## Project structure

```text
├── backend/
│   └── app/
│       ├── config/      # Database connection
│       ├── routes/      # API endpoints
│       ├── schemas/     # Request and response models
│       ├── services/    # Billing, sales, AI, PDF, reports
│       └── utils/       # Auth helpers
└── frontend/
    └── src/
        ├── components/
        ├── context/
        ├── pages/
        └── services/
```

## Known limitations and roadmap

- [ ] Include the PDF link in the WhatsApp invoice template message
- [ ] Verify ownership of a WhatsApp number before linking it
- [ ] Add number linking to the dashboard
- [ ] Widen the Telugu and Hindi fallback beyond a few products
- [ ] Add automated tests

## Author

**Hemanth Reddy** ([@khr7585](https://github.com/khr7585))
