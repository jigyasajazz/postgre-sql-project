# Bank Management System

A beginner-friendly web-based Bank Management System built using Python, Flask, PostgreSQL, HTML, and CSS.

---

## 📁 Project Folder Structure

```text
Bank_Management_System/
│
├── static/
│   └── css/
│       └── style.css        # Custom styles for the web application
│
├── templates/               # Jinja2 HTML templates for the UI
│
├── .env.example             # Template for environment variables (DB credentials, secret keys)
├── app.py                   # Main Flask application entry point and route handlers
├── database.py              # PostgreSQL database connection and helper functions
├── requirements.txt         # Python project dependencies
├── schema.sql               # PostgreSQL database schema and table definitions
└── README.md                # Project documentation and setup guide
```

---

## 📄 File Purposes & Overview

| File / Folder | Purpose |
| :--- | :--- |
| **`app.py`** | The main application file. Initializes the Flask app, defines URL routes (endpoints), handles incoming HTTP requests, and connects the user interface with database operations. |
| **`database.py`** | Database abstraction layer. Manages connections to PostgreSQL using `psycopg2`, loads database configuration, and provides reusable functions to run queries and initialize tables. |
| **`schema.sql`** | SQL script that defines the database structure. Specifies tables (`customers`, `accounts`, `transactions`), column types, primary keys, foreign key relationships, and validation constraints. |
| **`requirements.txt`** | Lists the required Python packages (`Flask`, `psycopg2-binary`, `python-dotenv`) so other developers can easily install all dependencies with a single command (`pip install -r requirements.txt`). |
| **`.env.example`** | An example configuration file showing required environment variables. Developers copy this to `.env` and fill in their actual local database credentials and secret keys without committing secrets to version control. |
| **`templates/`** | Stores the Jinja2 HTML files that make up the visual pages of the application (e.g., login, registration, dashboard, transfer money). |
| **`static/`** | Contains static assets served directly to the browser, such as CSS stylesheets, JavaScript files, and images. |
| **`static/css/`** | Specifically organizes CSS stylesheets (e.g., `style.css`) used to style and layout the web pages. |
| **`README.md`** | Provides project documentation, file structure details, and getting-started instructions. |

---

## 🚀 Getting Started (Initial Setup)

1. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up environment variables:**
   Copy `.env.example` to `.env` and update with your PostgreSQL credentials:
   ```bash
   cp .env.example .env
   ```

4. **Initialize PostgreSQL database:**
   Create a database named `bank_db` in PostgreSQL and initialize tables:
   ```bash
   python database.py
   ```

5. **Run the Flask application:**
   ```bash
   python app.py
   ```
