"""State definition for F1 Race Analyst graph."""

from typing import TypedDict, Optional, Annotated
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class RaceAnalysisState(TypedDict):
    """State shared across all agents in the graph."""
    
    # Messages for agent communication
    messages: Annotated[list[BaseMessage], add_messages]
    
    # Session info
    session_key: Optional[int]
    meeting_info: Optional[dict]  # Contains location, date, etc.
    
    # Optional focus on specific driver
    driver_focus: Optional[int]  # driver_number, e.g., 1 for Verstappen
    
    # Raw data fetched from API
    raw_data: dict  # Keys: "drivers", "laps", "stints", "weather", "pit", "team_radio"
    
    # Analysis results
    analysis: dict  # Structured insights from Analyst
    
    # Final output
    final_report: str
    
    # Routing
    next: str  # Next node to call
