# TechStore AI Customer Support Chatbot

An AI-powered customer support application built with Python, Streamlit, and Google Gemini API. It helps customers get instant answers, check order information, and create support tickets while providing administrators with a dashboard to manage customer interactions.

## Features

- **AI-Powered Chatbot:** Answers customer questions using Google Gemini.
- **FAQ Support:** Provides information about shipping, returns, payment methods, and other common questions.
- **Order Verification:** Retrieves order information after verifying customer details.
- **Human Support Tickets:** Allows customers to submit support requests with email validation.
- **Conversation History:** Saves customer conversations for future reference.
- **Admin Dashboard:** Displays conversations, support tickets, and ticket statistics.
- **Ticket Management:** Allows administrators to view and update ticket statuses.

## Technologies Used

- Python
- Google Gemini API
- Streamlit
- SQLite
- JSON
- python-dotenv

## Project Structure

```text
AI Customer Support/
│
├── data/
│   └── faqs.json
│
├── app.py
├── admin.py
├── chatbot.py
├── database.py
├── knowledge_base.py
├── prompts.py
├── ticket_manager.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/AhmadNawazTech/AI-Customer-Support.git
```

### 2. Open the Project Folder

```bash
cd AI-Customer-Support
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
```

Replace the placeholder with your Google Gemini API key.

**Important:** Never upload your `.env` file or expose your API key publicly.

### 6. Run the Customer Support Application

```bash
streamlit run app.py
```

### 7. Run the Admin Dashboard

Open another terminal and run:

```bash
streamlit run admin.py
```

## Learning Outcomes

Through this project, I gained practical experience with:

- Integrating an LLM using the Google Gemini API.
- Building conversational AI applications.
- Designing prompts for customer support tasks.
- Managing customer conversations and support tickets.
- Working with databases and structured data.
- Developing interactive applications with Streamlit.

## Author

**Ahmad Nawaz**

GitHub: [AhmadNawazTech](https://github.com/AhmadNawazTech)