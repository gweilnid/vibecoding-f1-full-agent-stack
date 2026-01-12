# F1 Race Analyst - Multi-Agent System 🏎️

![License](https://img.shields.io/badge/license-MIT-blue)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![React](https://img.shields.io/badge/react-18-blue)

A full-stack agentic application that acts as your personal Formula 1 Race Strategy Analyst. It uses a multi-agent system orchestrator (LangGraph) to fetch real race data from OpenF1, analyze tire strategies and lap times, and generate comprehensive race reports in real-time.

## 🏗️ System Architecture

The application consists of a React frontend and a FastAPI backend, communicating via REST and Server-Sent Events (SSE) for real-time streaming of agent activities.

```mermaid
graph TD
    User[User / Browser] <-->|HTTP & SSE| API[FastAPI Backend]
    
    subgraph "Backend Service"
        API <-->|Run Workflow| LangGraph[LangGraph Processor]
        LangGraph --> State[Shared State]
    end
    
    subgraph "External Services"
        LangGraph <-->|LLM Inference| OpenAI[OpenAI API]
        LangGraph <-->|Race Data| OpenF1[OpenF1 API]
    end
```

## 🤖 Multi-Agent Workflow

The core intelligence is powered by **LangGraph**, orchestrating four specialized agents working in a supervised loop.

```mermaid
graph TD
    Start((Start)) --> Supervisor
    
    Supervisor{Supervisor}
    Supervisor -->|Need Data| DataFetcher
    Supervisor -->|Data Ready| Analyst
    Supervisor -->|Analysis Ready| Narrator
    Supervisor -->|Report Done| End((End))
    
    subgraph "Worker Agents"
        DataFetcher[needed DataFetcher]
        Analyst[🧠 Analyst]
        Narrator[✍️ Narrator]
    end
    
    DataFetcher -->|Call Tool| ToolExecutor[Tool Executor]
    DataFetcher -->|Done| Supervisor
    ToolExecutor -->|Result| DataFetcher
    
    Analyst -->|Insights| Supervisor
    Narrator -->|Report| Supervisor
    
    style Supervisor fill:#f9f,stroke:#333,stroke-width:2px
    style End fill:#9f9,stroke:#333,stroke-width:2px
```

### Agents Explained
- **Supervisor**: The manager. specifices which agent should act next based on the current state.
- **DataFetcher**: Identifies what data is needed (laps, stints, weather) and calls the OpenF1 tools.
- **Analyst**: Processes the raw data to find strategies, undercuts, and tire degradation patterns.
- **Narrator**: Takes the structured analysis and writes a compelling, sports-journalism style report.

---

## 🚀 Getting Started

### Prerequisites
- Python 3.10+
- Node.js & npm
- [OpenAI API Key](https://platform.openai.com/)

### 1. Backend Setup

```bash
# Clone the repository
git clone https://github.com/gweilnid/vibecoding-f1-full-agent-stack.git
cd vibecoding-f1-full-agent-stack

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 2. Frontend Setup

```bash
cd frontend

# Install dependencies
npm install
```

## 🏃‍♂️ Usage

### Running the Web Application (Recommended)

1. **Start the Backend Server**:
   ```bash
   # From root directory
   uvicorn api:app --reload
   ```
   Server will start at `http://localhost:8000`.

2. **Start the Frontend**:
   ```bash
   # From frontend directory
   npm run dev
   ```
   Open `http://localhost:5173` in your browser.

### Running via CLI

You can also run a quick analysis directly from the terminal:

```bash
# Analyze a specific race
python main.py --year 2023 --gp "Italy"

# Focus on a specific driver (e.g., Verstappen #1)
python main.py --year 2023 --gp "Netherlands" --driver 1

# Free-form query
python main.py --query "Analyze the tire strategy at the 2023 Monaco GP"
```

## 🛠️ Tech Stack
- **Framework**: LangChain & LangGraph
- **LLM**: OpenAI GPT-4o-mini
- **Data Source**: [OpenF1 API](https://openf1.org/)
- **Backend**: FastAPI
- **Frontend**: React + Vite + Tailwind CSS

## 📄 License
MIT