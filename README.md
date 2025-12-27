# 🤖 NexusAgent: Multi-Agent Course & Support Concierge

NexusAgent is a sophisticated **Multi-Agent System** designed to handle academic queries, student support, and order management for an online learning platform. It utilizes a **Supervisor-Specialist architecture** to intelligently route user requests to specialized AI agents.

## 🚀 Key Features

-   **Intelligent Routing**: A Supervisor Agent that understands user intent and delegates tasks.
-   **Specialized Workers**:
    -   **Academic Specialist**: Manages course schedules and timing details.
    -   **Support Specialist**: Handles order history, student data retrieval, and ticket creation.
-   **Neon PostgreSQL Integration**: Real-time data persistence and retrieval from a serverless database.
-   **Modern UI**: A sleek, dark-themed "Glassmorphism" chat interface built with FastAPI and Vanilla JS.
-   **Secure Configuration**: Uses environment variables to protect sensitive API keys and database strings.

## 🏗️ Architecture

The system follows a hierarchical delegation pattern:
1.  **User Interface**: Frontend captures user input.
2.  **FastAPI Backend**: Bridges the UI to the LangChain logic.
3.  **Supervisor (The Brain)**: Analyzes the query and decides which specialist to call.
4.  **Specialists (The Workers)**: Execute specialized tools (SQL queries) to fetch or update data.
5.  **Neon DB**: The source of truth for all course, student, and order data.

## 🛠️ Tech Stack
-   **Intelligence**: LangChain, OpenAI (GPT-4o-mini)
-   **Backend**: FastAPI, Uvicorn
-   **Database**: Neon PostgreSQL (via `psycopg2`)
-   **Frontend**: HTML5, CSS3 (Vanilla), JavaScript (ES6)

## 📋 Installation & Setup

### 1. Prerequisites
-   Python 3.10+
-   An OpenAI API Key
-   A Neon DB (PostgreSQL) connection string

### 2. Clone and Install
```bash
# Navigate to the project directory
cd multi_agent

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Setup
Create a `.env` file in the root directory and add your credentials:
```env
OPENAI_API_KEY=your_openai_key_here
NEON_DB_URL=your_neon_postgresql_url_here
```

### 4. Run the Application
```bash
python app.py
```
Open your browser and navigate to **`http://localhost:8000`**.

## 💬 Example Queries
-   *"What is the schedule for the AI Architect Mastery course?"*
-   *"Who are our registered students?"*
-   *"Fetch my order history for email priya@gmail.com"*
-   *"I have a payment issue, please raise a support ticket."*

## 🔒 Security
Sensitive information like API keys and database URLs are stored in the `.env` file and are excluded from version control via `.gitignore`.
