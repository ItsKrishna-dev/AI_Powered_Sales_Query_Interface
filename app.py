import streamlit as st
import requests
from datetime import datetime

# PAGE CONFIG
st.set_page_config(page_title="Sales Dashboard", layout="wide")

# Initialize session state for chat history
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# THEME AWARE STYLING
theme = st.get_option("theme.base")
is_dark_mode = theme == "dark"

primary_bg = "#1f1f1f" if is_dark_mode else "#ffffff"
primary_text = "#f0f2f6" if is_dark_mode else "#1f1f1f"
header_bg = "#333" if is_dark_mode else "#1f77b4"
header_text = "#ffffff"

# CUSTOM CSS
st.markdown(f"""
<style>
    .data-table {{
        width: 100%;
        border-collapse: collapse;
        margin: 1rem 0;
        font-size: 0.95rem;
    }}
    .data-table th {{
        background-color: {header_bg};
        color: {header_text};
        padding: 12px;
        text-align: left;
        border: 1px solid #ccc;
    }}
    .data-table td {{
        padding: 10px;
        border: 1px solid #ddd;
        color: {primary_text};
        background-color: {primary_bg};
    }}
    .data-table tr:nth-child(even) {{
        background-color: {'#2b2b2b' if is_dark_mode else '#f2f2f2'};
    }}
    .data-table tr:hover {{
        background-color: {'#3a3a3a' if is_dark_mode else '#e8f4fd'};
    }}
    .chat-sql {{
        background-color: {'#1a1a1a' if is_dark_mode else '#f8f9fa'};
        padding: 0.5rem;
        border-radius: 0.3rem;
        border: 1px solid {'#444' if is_dark_mode else '#ddd'};
        font-family: monospace;
        font-size: 0.8rem;
        margin: 0.5rem 0;
    }}
</style>
""", unsafe_allow_html=True)

# CONFIG
API_URL = "http://localhost:8000"


def make_api_request(question):
    try:
        response = requests.post(f"{API_URL}/query", json={"question": question}, timeout=30)
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": f"API Error: {response.status_code}"}
    except Exception as e:
        return {"error": f"Connection Error: {str(e)}"}


def format_value(value, column_name):
    if value is None: return "N/A"
    if any(w in column_name.lower() for w in ['amount', 'price', 'cost', 'revenue', 'value', 'spent']):
        return f"₹{value:,.2f}" if isinstance(value, (int, float)) else value
    if "rating" in column_name.lower() and isinstance(value, (int, float)):
        return f"{value:.1f}"
    if any(w in column_name.lower() for w in ['count', 'orders', 'sales']) and isinstance(value, (int, float)):
        return f"{int(value):,}"
    if "percent" in column_name.lower() or "%" in str(value):
        return f"{value:.1f}%" if isinstance(value, (int, float)) else str(value)
    return f"{value:,.2f}" if isinstance(value, float) else f"{value:,}" if isinstance(value, int) else str(value)


def create_html_table(data):
    if not data: return "No data available"
    headers = list(data[0].keys())
    html = '<table class="data-table"><thead><tr>'
    html += ''.join(f"<th>{h.replace('_', ' ').title()}</th>" for h in headers)
    html += "</tr></thead><tbody>"
    for row in data:
        html += "<tr>" + "".join(f"<td>{format_value(row.get(h, ''), h)}</td>" for h in headers) + "</tr>"
    html += "</tbody></table>"
    return html


def add_to_chat_history(question, result):
    # Add question and result to chat history
    timestamp = datetime.now().strftime("%H:%M")
    chat_entry = {
        "timestamp": timestamp,
        "question": question,
        "result": result
    }
    st.session_state.chat_history.append(chat_entry)


def truncate_question(question, max_length=45):
    # Truncate question for display in expander
    if len(question) <= max_length:
        return question
    return question[:max_length] + "..."


def display_chat_history():
    # Display chat history in sidebar with questions as headers
    if not st.session_state.chat_history:
        st.info("No chat history yet. Start asking questions!")
        return
    st.markdown("### Recent Conversations")

    # Show last 8 conversations (most recent first)
    for i, chat in enumerate(reversed(st.session_state.chat_history[-10:])):
        question_display = truncate_question(chat['question'])
        expander_header = f"{question_display}"
        with st.expander(expander_header, expanded=False):
            # Show full question if truncated
            if len(chat['question']) > 45:
                st.markdown(f"**Full Question:** {chat['question']}")

            st.caption(f"{chat['timestamp']}")

            if "error" in chat['result']:
                st.error(f"{chat['result']['error']}")
            else:
                # Show generation method if available
                if chat['result'].get('generation_method'):
                    method = chat['result']['generation_method']
                    if method == "ai_generated":
                        st.success("AI Generated")
                    elif method == "rule_based":
                        st.info("Rule Based")
                    else:
                        st.warning("Fallback")

                # Show SQL query WITHOUT nested expander - use code block instead
                if chat['result'].get('sql_query'):
                    st.markdown("**SQL Query:**")
                    st.code(chat['result']['sql_query'], language="sql")

                # Show summary
                if chat['result'].get('formatted_response'):
                    response_preview = chat['result']['formatted_response'][:120] + "..." if len(
                        chat['result']['formatted_response']) > 120 else chat['result']['formatted_response']
                    st.markdown(f"**Result:** {response_preview}")

                # Action buttons
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(f"Rerun", key=f"rerun_{i}", use_container_width=True):
                        st.session_state.query = chat['question']
                        st.rerun()

                with col2:
                    if st.button(f"Copy", key=f"copy_{i}", use_container_width=True):
                        st.session_state.query = chat['question']
                        st.success("Copied!")
                        st.rerun()


def clear_chat_history():
    """Clear all chat history"""
    st.session_state.chat_history = []
    st.success("Chat history cleared!")
    st.rerun()


def display_results(result, question=None):
    if "error" in result:
        st.error(result["error"])
        return

    with st.expander("Generated SQL Query"):
        st.code(result.get("sql_query", ""), language="sql")

    formatted_response = result.get("formatted_response", "")
    results = result.get("results", [])

    if formatted_response:
        st.subheader("Summary")
        st.info(formatted_response)

    if not results:
        st.warning("No results found.")
        return

    if len(results) == 1:
        st.subheader("Key Metrics")
        cols = st.columns(len(results[0]))
        for i, (k, v) in enumerate(results[0].items()):
            with cols[i]:
                st.metric(k.replace("_", " ").title(), format_value(v, k))
    else:
        st.subheader("Detailed Results")
        st.markdown(create_html_table(results), unsafe_allow_html=True)

        if len(results) > 10:
            csv_data = ",".join(results[0].keys()) + "\n"
            for row in results:
                csv_data += ",".join([str(row.get(col, "")) for col in row]) + "\n"
            st.download_button("Download as CSV", data=csv_data, file_name="results.csv", mime="text/csv")


# MAIN TITLE
st.title("Sales Analysis Chatbot")

# SIDEBAR
with st.sidebar:
    st.header("Quick Insights")

    queries = {
        "Total Revenue": "What's our total revenue?",
        "Monthly Revenue": "Show monthly revenue trends",
        "Top Customers": "Show top 10 customers by spending",
        "VIP Customers": "Show all VIP customers",
        "Best Sellers": "Show top 10 best-selling products",
        "Highest Revenue Products": "List products with the highest total revenue from order items",
        "Most Discounted Products": "Which products have the most discounts applied?",
    }

    for label, query in queries.items():
        if st.button(label, key=f"quick_{label}"):
            st.session_state.query = query
            st.rerun()

    st.divider()

    # Chat History Section
    st.header("Chat History")
    col_history1, col_history2 = st.columns(2)
    with col_history1:
        if st.button("Clear History", use_container_width=True):
            clear_chat_history()


    # Display chat history
    display_chat_history()

    st.divider()

    # System Status
    st.caption("System Status")
    try:
        r = requests.get(f"{API_URL}/health", timeout=3)
        st.success("API Online" if r.status_code == 200 else "API Responding")
    except:
        st.error("Cannot connect to API")

# MAIN AREA
col1, col2 = st.columns([3, 1])

with col1:
    # Input section
    question = st.text_input(
        "\nAsk a question about your sales data:",
        st.session_state.get("query", ""),
        placeholder="e.g., What's our total revenue this month?"
    )

    # Button row
    btn_col1, btn_col2 = st.columns([3, 1])

    with btn_col1:
        btn_ask = st.button("Ask", type="primary", use_container_width=True)

    with btn_col2:
        btn_clear = st.button("Clear", use_container_width=True)

    # Handle clear button
    if btn_clear:
        st.session_state.query = ""
        st.rerun()

    # Process question
    if btn_ask and question.strip():
        with st.spinner("Processing your request..."):
            response = make_api_request(question.strip())

            # Add to chat history
            add_to_chat_history(question.strip(), response)

            # Display results
            display_results(response, question.strip())

    elif btn_ask:
        st.warning("Please enter a question.")

with col2:
    st.subheader("Sample Queries")
    samples = [
        "Show top 5 best-selling products",
        "What's the average order value?",
        "Show recent orders",
        "Show orders by status",
        "Show order items with unit price and discount percentage"
    ]

    for q in samples:
        if st.button(q, key=f"sample_{q}"):
            st.session_state.query = q
            st.rerun()