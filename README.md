# 🎓 Student Support Assistant

A structured LLM classification prototype that categorizes student inquiries into **IT**, **Fees**, or **General** support and recommends an appropriate next step. Built with **Pydantic v2**, **FastAPI**, and **Streamlit**, along with a companion Google Colab notebook (`PROJECT_APP_2.ipynb`) featuring an `ipywidgets` interface and automated unit tests.

## ✨ Key Features
* **Strict Schema Validation:** Uses Pydantic `StringConstraints` (3–500 character requests, 1–300 character replies) and `Literal["IT", "Fees", "General"]` to enforce valid input and structured JSON output.
* **Role-Separated Prompting:** Separates `system` and `user` prompt messages with explicit guardrails against invented policies, password requests, or unverified promises.
* **Graceful Error & Outage Handling:** Safely handles validation errors (`422`), malformed model outputs (`502`), and simulated provider outages (`503`) without exposing raw tracebacks.
* **Interactive Streamlit Web App (`app.py`):** Includes one-click sample buttons (`IT`, `Fees`, `General`), color-coded category badges, live session ticket counters, and a simulated service outage toggle in the sidebar.
* **Automated Evaluation (`PROJECT_APP_2.ipynb`):** Includes a 9-case test suite verifying routing accuracy, schema constraints, and error handling via FastAPI `TestClient`.

## 📂 Project Structure
```text
├── app.py                  # Interactive Streamlit web interface
├── PROJECT_APP_2.ipynb     # Google Colab notebook with FastAPI TestClient, 9 unit tests & ipywidgets UI
├── requirements.txt        # Python dependencies for deployment
└── README.md               # Project documentation