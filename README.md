# 💬 TechStore AI Customer Support

An AI-powered customer support chatbot built with **Python, Streamlit, and Google's Gemini API**. It helps customers get answers to frequently asked questions, check order status, track shipments, and request human support through support tickets.

The project combines **LLM function calling, semantic search, conversation management, and database integration** to provide a practical customer support experience.

## 🚀 Features

### 🤖 AI Customer Support
- Conversational AI assistant powered by Google's Gemini API.
- Professional customer support responses.
- Maintains conversation history during a session.
- Uses a custom system prompt to guide AI behavior.
- Handles questions about products, orders, payments, delivery, and returns.

### 🔍 Semantic FAQ Search
- Uses Gemini embeddings for semantic similarity search.
- Understands customer questions even when their wording differs from stored FAQs.
- Retrieves relevant answers from the FAQ database.
- Uses a similarity threshold to avoid returning unrelated answers.

### ⚙️ Gemini Function Calling
The AI assistant can select and execute backend functions when required.

Available functions include:
- `check_order` — verifies order information and retrieves order status.
- `get_tracking` — retrieves shipment tracking information.
- `get_shipping_policy` — provides shipping policy details.

Backend functions handle actual database operations rather than allowing the AI to invent order information.

### 📦 Order Management
- Checks order status.
- Verifies customer email before accessing private order information.
- Retrieves tracking numbers when available.
- Handles orders without tracking information.
- Prevents unauthorized access to order details.

### 🎫 Human Support Tickets
- Customers can submit support requests.
- Validates required fields and email addresses.
- Stores support tickets in SQLite.
- Generates ticket IDs for submitted requests.

### 📊 Admin Dashboard
- Displays customer conversations.
- Provides support ticket records and statistics.
- Shows open support tickets.
- Allows ticket status management:
  - Open
  - In Progress
  - Resolved

### 🎨 Responsive Chatbot Interface
- Professional Streamlit interface.
- Responsive styling for desktop, tablet, and mobile screens.
- Chat history and new conversation functionality.
- Human support form in the sidebar.

## 🛠️ Technologies Used

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Streamlit | Chatbot UI and admin dashboard |
| Google Gemini API | AI responses and function calling |
| Gemini Embeddings | Semantic FAQ search |
| SQLite | Database management |
| python-dotenv | Environment variable management |
| JSON | FAQ data storage |
| Git & GitHub | Version control and project hosting |

## 🏗️ Project Architecture

The application separates the user interface, AI logic, database operations, and backend tools.

```text
Customer
   |
   v
Streamlit Chatbot (app.py)
   |
   v
Chatbot Controller (chatbot.py)
   |
   +------------------------+
   |                        |
   v                        v
Semantic FAQ Search     Gemini AI Agent
(faq_service.py)        (gemini_tools.py)
                            |
                            v
                       Function Calling
                            |
                  +---------+---------+
                  |         |         |
                  v         v         v
               Check     Tracking   Shipping
               Order     Details    Policy
                  |         |         |
                  +---------+---------+
                            |
                            v
                       order_tools.py
                            |
                            v
                       SQLite Database

Human Support:
Streamlit Form --> ticket_manager.py --> SQLite Database

Admin Dashboard:
admin.py --> Conversations and Support Tickets
```

## 📁 Project Structure

```text
AI Customer Support/
│
├── app.py
├── admin.py
├── chatbot.py
├── database.py
├── ticket_manager.py
├── prompts.py
├── faq_service.py
├── gemini_tools.py
├── order_tools.py
│
├── data/
│   └── faqs.json
│
├── tests/
│   ├── __init__.py
│   ├── test_faq_service.py
│   ├── test_gemini_agent.py
│   ├── test_gemini_tools.py
│   └── test_order_tools.py
│
├── learning/
│   ├── embeddings/
│   ├── error-handling/
│   ├── function-calling/
│   ├── gemini-basics/
│   ├── optimization/
│   ├── safety/
│   ├── schemas/
│   └── streaming/
│
├── .env
├── .gitignore
├── README.md
├── requirements.txt
└── support.db
```

**Main application files:**

- `app.py` — Customer chatbot interface.
- `admin.py` — Admin dashboard.
- `chatbot.py` — Main conversation and AI response logic.
- `database.py` — SQLite database initialization and data access.
- `ticket_manager.py` — Support ticket creation and management.
- `prompts.py` — Gemini system instructions.
- `faq_service.py` — Semantic FAQ search using embeddings.
- `gemini_tools.py` — Gemini function declarations and agent execution.
- `order_tools.py` — Backend order and shipping functions.
- `data/faqs.json` — Frequently asked questions and answers.

The `learning/` directory contains practical Gemini API exercises, while `tests/` contains application test scripts.

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/AhmadNawazTech/AI-Customer-Support.git
```

```bash
cd AI-Customer-Support
```

### 2. Create a Virtual Environment

```bash
py -3.13 -m venv venv
```

### 3. Activate the Environment

For Git Bash:

```bash
source venv/Scripts/activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=your_supported_gemini_model
```

Replace the example values with your actual Gemini API credentials and supported model.

**Important:** Never upload your `.env` file or expose your API key publicly.

### 6. Run the Customer Chatbot

```bash
streamlit run app.py
```

### 7. Run the Admin Dashboard

Open another terminal, activate the same virtual environment, and run:

```bash
streamlit run admin.py
```

## 🧪 Running Tests

Run the test modules from the project root:

```bash
py -m tests.test_order_tools
```

```bash
py -m tests.test_gemini_tools
```

```bash
py -m tests.test_gemini_agent
```

```bash
py -m tests.test_faq_service
```

These tests cover order operations, Gemini tools, agent behavior, and semantic FAQ search.

## 🔐 Security and Data Handling

- API credentials are stored in environment variables.
- Customer email verification is required before retrieving private order information.
- Order information is retrieved through backend functions.
- The AI assistant is instructed not to invent order details or company policies.
- SQLite stores application conversations, orders, and support tickets.

**Deployment note:** The current admin dashboard is intended for local development and demonstration. Add authentication and appropriate access controls before exposing administrative functionality publicly.


## Database backends (upgrade in progress)

The upgrade branch supports **SQLite for local development** and **Neon PostgreSQL for hosted deployment**. Set `DATABASE_URL` to a PostgreSQL connection string to select PostgreSQL; otherwise the application uses `SQLITE_DB_PATH` (default: `support.db`).

- Run `pip install -r requirements.txt` to install the PostgreSQL driver as well as the existing application dependencies.
- Copy `.env.example` to `.env` for local development.
- For Streamlit Community Cloud, configure `DATABASE_URL`, `GEMINI_API_KEY`, and `GEMINI_MODEL` in the app's Secrets settings.
- Schema initialization is idempotent and adds the new conversation and ticket columns to an existing SQLite database without deleting its rows.
- Demo orders seed automatically in SQLite by default. PostgreSQL demo seeding is disabled unless `SEED_DEMO_DATA=true` is explicitly set.

See [`docs/DATABASE_SETUP.md`](docs/DATABASE_SETUP.md) for configuration, migration limits, retention behavior, and tests. This upgrade branch is still under development; the full production feature set has not yet been implemented or verified.

## 🎯 Project Goals

This project was developed to gain practical experience with:

- Gemini API integration.
- Large Language Model (LLM) applications.
- Function calling and tool execution.
- Semantic search and embeddings.
- Prompt engineering.
- Backend and database integration.
- AI-powered customer support workflows.
- Streamlit application development.
- Testing and project organization.

## 🔮 Future Improvements

- User authentication and role-based access control.
- Persistent conversation history for individual customers.
- More advanced product and inventory integrations.
- Improved analytics and reporting.
- Production database deployment.
- More comprehensive automated testing.
- Deployment to a cloud hosting platform.

## 👨‍💻 Developer

**Ahmad Nawaz**

Full-Stack Developer | AI Application Developer

- GitHub: https://github.com/AhmadNawazTech

---

*Built as a practical AI application to explore real-world customer support automation using Python and Google's Gemini API.*

## Staff authentication and ticket permissions

The support dashboard uses individual staff accounts. The first administrator is created once from `STAFF_BOOTSTRAP_EMAIL`, `STAFF_BOOTSTRAP_NAME`, and `STAFF_BOOTSTRAP_PASSWORD` in `.env` or Streamlit Secrets. The bootstrap password must be at least 12 characters, is stored only as a salted scrypt hash, and must be changed at first sign-in. Remove the bootstrap settings after the first administrator has been created.

Administrators can create, deactivate, and reactivate support-agent accounts. Each new agent receives a generated temporary password and must change it at first sign-in. Administrators can see and assign all tickets. Support agents can see and update only tickets assigned to their own staff account; the database query enforces this restriction. See [docs/STAFF_AUTH_SETUP.md](docs/STAFF_AUTH_SETUP.md) for setup instructions.
