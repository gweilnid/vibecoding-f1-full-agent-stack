"""FastAPI backend for F1 Race Analyst."""

import asyncio
import json
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse

from graph import run_analysis, run_analysis_stream
from tools.openf1 import get_session_key

load_dotenv()

app = FastAPI(
    title="F1 Race Analyst API",
    description="Multi-agent system for analyzing F1 race strategies",
    version="1.0.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class AnalyzeRequest(BaseModel):
    """Request body for race analysis."""
    year: int
    gp: str
    driver_number: Optional[int] = None


class SessionInfo(BaseModel):
    """Session information."""
    session_key: int
    location: str
    country: str
    date_start: str


# Available GPs for dropdown
AVAILABLE_GPS = [
    "Bahrain", "Saudi Arabia", "Australia", "Azerbaijan", "Miami",
    "Monaco", "Spain", "Canada", "Austria", "Great Britain",
    "Hungary", "Belgium", "Netherlands", "Italy", "Singapore",
    "Japan", "Qatar", "United States", "Mexico", "Brazil", "Las Vegas", "Abu Dhabi"
]


@app.get("/api/gps")
async def get_available_gps():
    """Get list of available Grand Prix locations."""
    return {"gps": AVAILABLE_GPS}


@app.get("/api/years")
async def get_available_years():
    """Get list of available years."""
    return {"years": list(range(2023, 2027))}


@app.post("/api/analyze")
async def analyze_race(request: AnalyzeRequest):
    """
    Analyze a race and return the report.
    For simplicity, this is synchronous. See /api/analyze/stream for SSE.
    """
    query = f"Analyze the {request.year} {request.gp} Grand Prix race strategy"
    if request.driver_number:
        query += f", focusing on driver #{request.driver_number}"
    
    try:
        report = run_analysis(query)
        return {"report": report, "query": query}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/analyze/stream")
async def analyze_race_stream(request: AnalyzeRequest):
    """
    Analyze a race with Server-Sent Events for real-time updates.
    """
    query = f"Analyze the {request.year} {request.gp} Grand Prix race strategy"
    if request.driver_number:
        query += f", focusing on driver #{request.driver_number}"
    
    async def event_generator():
        try:
            # Run the graph and stream events
            for event in run_analysis_stream(query):
                # Parse event to determine status
                node_name = list(event.keys())[0]
                state_update = event[node_name]
                
                message = ""
                if node_name == "Supervisor":
                    next_node = state_update.get("next", "")
                    if next_node == "DataFetcher":
                        message = "🔍 Identifying data needs..."
                    elif next_node == "Analyst":
                        message = "🧠 Starting analysis phase..."
                    elif next_node == "Narrator":
                        message = "✍️ Preparation for narrative..."
                    elif next_node == "FINISH":
                        message = "🏁 Finalizing report..."
                
                elif node_name == "DataFetcher":
                    message = "📊 Fetching data from OpenF1..."
                
                elif node_name == "ToolExecutor":
                    # Tool outputs
                    message = "🛠️ Processing API data..."
                
                elif node_name == "Analyst":
                    message = "📈 Analyzing race strategy & tire degradations..."
                
                elif node_name == "Narrator":
                    message = "📝 Writing final race report..."
                
                if message:
                    yield {
                        "event": "status",
                        "data": json.dumps({"stage": node_name.lower(), "message": message})
                    }
                
                # specific check for final report
                if "final_report" in state_update and state_update["final_report"]:
                     yield {
                        "event": "report",
                        "data": json.dumps({"report": state_update["final_report"]})
                    }
                    
            yield {
                "event": "status",
                "data": json.dumps({"stage": "complete", "message": "✅ Analysis complete!"})
            }
                    
        except Exception as e:
            yield {
                "event": "error",
                "data": json.dumps({"error": str(e)})
            }
    
    return EventSourceResponse(event_generator())


@app.get("/api/session/{year}/{location}")
async def get_session(year: int, location: str):
    """Get session info for a specific race."""
    try:
        result = get_session_key.invoke({"year": year, "location": location, "session_type": "Race"})
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy", "service": "f1-race-analyst"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
