# Sales Data Chatbot

AI-powered sales analytics chatbot that converts natural language questions into SQL queries using FastAPI backend, Google Gemini AI, and Streamlit frontend.

## Quick Setup

### Prerequisites

- Python 3.8+
- Google Gemini API key ([Get free key](https://ai.google.dev/))


### Installation

```bash
# Clone project
git clone <repository-url>
cd sales-chatbot-project

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # Linux/Mac

# Install dependencies
pip install fastapi uvicorn streamlit requests google-generativeai faker
```


### Configure Gemini API Key

**Option 1: Environment Variable (Recommended)**

```bash
# Windows
set GEMINI_API_KEY=your_api_key_here

# Linux/Mac
export GEMINI_API_KEY="your_api_key_here"
```

**Option 2: Direct Configuration**
Edit `main.py` line 21:

```python
GEMINI_API_KEY = "your_actual_api_key_here"
```
### Database Setup

```bash
# Create database with sample data (run once)
python create_optimized_database.py
```
### Launch Application

**Terminal 1 - Backend:**
```bash
python main.py
# Runs on: http://localhost:8000
```
**Terminal 2 - Frontend:**
```bash
streamlit run app.py
# Opens: http://localhost:8501
```
## Project Structure
```
sales-chatbot-project/
├── main.py                          # FastAPI backend
├── app.py                           # Streamlit frontend
├── database.py                      # Database setup
├── sales.db                         # SQLite database
└── requirements.txt                 # Dependencies
```

## Database Schema

- **Categories** (15 records) - Product categories with hierarchy
- **Products** (30 records) - Product catalog with pricing
- **Customers** (1,000 records) - Customer demographics
- **Orders** (3,000+ records) - Order transactions
- **Order Items** (6,000+ records) - Detailed line items