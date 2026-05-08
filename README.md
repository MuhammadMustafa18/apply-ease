# Apply-Ease: Smart Job Application Assistant

Apply-Ease is a sophisticated, AI-powered tool designed to streamline the job application process. Inspired by the minimalist and warm design philosophy of Anthropic's Claude, Apply-Ease helps you evaluate how well your resumes match job descriptions and automatically optimizes them for better ATS compatibility.

![Apply-Ease Hero Placeholder](frontend/src/assets/hero.png)

## 🌟 Key Features

-   **Intelligent Evaluation:** Uses Llama 3.3 (70B) via Groq to provide detailed, weighted scoring (out of 5.0) of your resume against any job description.
-   **Automated Job Fetching:**
    -   **Gmail Integration:** Directly fetch job postings from your inbox.
    -   **Indeed Scraping:** Automatically extract and scrape job details from Indeed email notifications using Firecrawl.
-   **Smart Resume Matching:**
    -   Analyzes multiple uploaded resumes to find the best fit for a specific role.
    -   If no existing resume scores well, the system **synthesizes a new, hyper-optimized ATS-friendly resume** based on your master profile.
-   **LangGraph-Powered Workflow:** Features a complex multi-step agentic workflow for evaluation, shortlisting, and resume synthesis.
-   **Beautiful Claude-Inspired UI:** A "literary salon" aesthetic with warm parchment tones, serif typography, and a calm, focused user experience.

## 🛠️ Tech Stack

### Frontend
-   **Framework:** React (TypeScript)
-   **Build Tool:** Vite
-   **Styling:** Tailwind CSS (Custom Claude Theme)
-   **Icons:** Lucide React

### Backend
-   **Framework:** FastAPI (Python)
-   **AI Orchestration:** LangChain & LangGraph
-   **LLMs:** Llama 3.3 70B & Llama 3.1 8B (via Groq)
-   **Data Extraction:** Firecrawl (for Indeed scraping)
-   **APIs:** Google Gmail API
-   **Database:** SQLite (SQLAlchemy)

## 🚀 Getting Started

### Prerequisites
-   Python 3.10+
-   Node.js 18+
-   Groq API Key
-   Firecrawl API Key
-   Google Cloud Console Credentials (for Gmail API)

### Backend Setup
1.  Navigate to the `backend` directory:
    ```bash
    cd backend
    ```
2.  Create a virtual environment and activate it:
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```
3.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```
4.  Create a `.env` file in the project root with the following:
    ```env
    GROQ_API_KEY=your_groq_key
    FIRECRAWL_API_KEY=your_firecrawl_key
    CLIENT_ID=your_google_client_id
    CLIENT_SECRET=your_google_client_secret
    ```
5.  Run the server:
    ```bash
    uvicorn main:app --reload
    ```

### Frontend Setup
1.  Navigate to the `frontend` directory:
    ```bash
    cd frontend
    ```
2.  Install dependencies:
    ```bash
    npm install
    ```
3.  Start the development server:
    ```bash
    npm run dev
    ```

## 📂 Project Structure

```text
├── backend/            # FastAPI server & AI logic
│   ├── main.py         # Entry point & API routes
│   ├── graph.py        # LangGraph workflow definition
│   ├── resume_parser.py # PDF/Docx parsing logic
│   ├── gmail_fetch.py   # Google API integration
│   └── indeed_extract.py # Firecrawl scraping logic
├── frontend/           # React application
│   ├── src/
│   │   ├── components/ # UI components
│   │   ├── App.tsx     # Main routing
│   │   └── index.css   # Global styles & Tailwind config
├── data/               # Master profile & static data
└── resumes/            # Storage for uploaded resumes
```

## 📜 License
MIT License - See [LICENSE](LICENSE) for details. (Note: Create a LICENSE file if needed)
