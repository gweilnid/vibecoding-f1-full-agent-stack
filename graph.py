"""LangGraph workflow for F1 Race Analyst."""

import json
from typing import Literal

from langchain_core.messages import HumanMessage, AIMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from state import RaceAnalysisState
from agents import (
    create_data_fetcher_agent,
    create_analyst_agent,
    create_narrator_agent,
    create_supervisor_agent,
)
from tools.openf1 import get_session_key, get_race_data, get_driver_info


def create_graph(model_name: str = "gpt-4o-mini"):
    """Create and compile the F1 Race Analyst graph."""
    
    llm = ChatOpenAI(model=model_name, temperature=0)
    
    # Create agents
    data_fetcher_agent, data_fetcher_tools = create_data_fetcher_agent(llm)
    analyst_agent = create_analyst_agent(llm)
    narrator_agent = create_narrator_agent(llm)
    supervisor_agent = create_supervisor_agent(llm)
    
    # Tool node for data fetcher
    tool_node = ToolNode(data_fetcher_tools)
    
    # ========================================================================
    # NODE FUNCTIONS
    # ========================================================================
    
    def supervisor_node(state: RaceAnalysisState) -> dict:
        """Supervisor decides next agent based on state (deterministic)."""
        # Check state to determine next step
        raw_data = state.get("raw_data", {})
        analysis = state.get("analysis", {})
        final_report = state.get("final_report", "")
        
        # Deterministic routing based on what's completed
        if final_report and len(final_report) > 50:
            # Report is done
            return {"next": "FINISH"}
        elif analysis.get("content"):
            # Analysis done, need report
            return {"next": "Narrator"}
        elif raw_data and len(raw_data) >= 3:
            # Have enough data (at least 3 data types), analyze
            return {"next": "Analyst"}
        else:
            # Need more data
            return {"next": "DataFetcher"}
    
    def data_fetcher_node(state: RaceAnalysisState) -> dict:
        """Data Fetcher calls OpenF1 API tools."""
        response = data_fetcher_agent.invoke({"messages": state["messages"]})
        return {"messages": [response]}
    
    def tool_executor_node(state: RaceAnalysisState) -> dict:
        """Execute tools called by Data Fetcher."""
        last_message = state["messages"][-1]
        if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
            return {}
        
        tool_results = []
        raw_data = state.get("raw_data", {})
        session_key = state.get("session_key")
        meeting_info = state.get("meeting_info")
        
        for tool_call in last_message.tool_calls:
            tool_name = tool_call["name"]
            tool_args = tool_call["args"]
            
            # Execute the tool
            if tool_name == "get_session_key":
                result = get_session_key.invoke(tool_args)
                if "session_key" in result:
                    session_key = result["session_key"]
                    meeting_info = result
            elif tool_name == "get_race_data":
                result = get_race_data.invoke(tool_args)
                data_type = tool_args.get("data_type", "unknown")
                raw_data[data_type] = result
            elif tool_name == "get_driver_info":
                result = get_driver_info.invoke(tool_args)
                raw_data["drivers"] = result
            else:
                result = {"error": f"Unknown tool: {tool_name}"}
            
            tool_results.append(
                ToolMessage(
                    content=json.dumps(result) if isinstance(result, (dict, list)) else str(result),
                    tool_call_id=tool_call["id"],
                )
            )
        
        return {
            "messages": tool_results,
            "raw_data": raw_data,
            "session_key": session_key,
            "meeting_info": meeting_info,
        }
    
    def analyst_node(state: RaceAnalysisState) -> dict:
        """Analyst processes raw data into insights."""
        # Add raw data context to messages
        raw_data = state.get("raw_data", {})
        data_summary = f"Raw race data available:\n"
        for key, value in raw_data.items():
            if isinstance(value, list):
                data_summary += f"- {key}: {len(value)} records\n"
            else:
                data_summary += f"- {key}: {value}\n"
        
        # Include sample of data for analysis
        data_context = f"\n\nData Summary:\n{data_summary}\n"
        if "stints" in raw_data:
            data_context += f"\nStints data (tire strategy):\n{json.dumps(raw_data['stints'][:30], indent=2)}\n"
        if "pit" in raw_data:
            data_context += f"\nPit stops:\n{json.dumps(raw_data['pit'][:20], indent=2)}\n"
        if "weather" in raw_data:
            data_context += f"\nWeather conditions:\n{json.dumps(raw_data['weather'][:10], indent=2)}\n"
        if "race_control" in raw_data:
            data_context += f"\nRace control messages:\n{json.dumps(raw_data['race_control'][:15], indent=2)}\n"
        
        messages_with_data = state["messages"] + [HumanMessage(content=data_context)]
        response = analyst_agent.invoke({"messages": messages_with_data})
        
        return {
            "messages": [response],
            "analysis": {"content": response.content},
        }
    
    def narrator_node(state: RaceAnalysisState) -> dict:
        """Narrator writes the final report."""
        analysis = state.get("analysis", {})
        meeting_info = state.get("meeting_info", {})
        
        context = f"Race: {meeting_info.get('location', 'Unknown')} {meeting_info.get('date_start', '')}\n"
        context += f"\nAnalysis to turn into report:\n{analysis.get('content', 'No analysis available')}"
        
        messages_with_analysis = state["messages"] + [HumanMessage(content=context)]
        response = narrator_agent.invoke({"messages": messages_with_analysis})
        
        return {
            "messages": [response],
            "final_report": response.content,
        }
    
    # ========================================================================
    # BUILD GRAPH
    # ========================================================================
    
    graph = StateGraph(RaceAnalysisState)
    
    # Add nodes
    graph.add_node("Supervisor", supervisor_node)
    graph.add_node("DataFetcher", data_fetcher_node)
    graph.add_node("ToolExecutor", tool_executor_node)
    graph.add_node("Analyst", analyst_node)
    graph.add_node("Narrator", narrator_node)
    
    # Set entry point
    graph.set_entry_point("Supervisor")
    
    # Routing from Supervisor
    def route_supervisor(state: RaceAnalysisState) -> Literal["DataFetcher", "Analyst", "Narrator", "__end__"]:
        next_agent = state.get("next", "DataFetcher")
        if next_agent == "FINISH":
            return END
        return next_agent
    
    graph.add_conditional_edges(
        "Supervisor",
        route_supervisor,
        {
            "DataFetcher": "DataFetcher",
            "Analyst": "Analyst",
            "Narrator": "Narrator",
            END: END,
        },
    )
    
    # DataFetcher -> ToolExecutor (if tools called) or back to Supervisor
    def route_data_fetcher(state: RaceAnalysisState) -> Literal["ToolExecutor", "Supervisor"]:
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "ToolExecutor"
        return "Supervisor"
    
    graph.add_conditional_edges(
        "DataFetcher",
        route_data_fetcher,
        {
            "ToolExecutor": "ToolExecutor",
            "Supervisor": "Supervisor",
        },
    )
    
    # ToolExecutor -> back to DataFetcher (for multi-step tool calling)
    graph.add_edge("ToolExecutor", "DataFetcher")
    
    # Analyst -> Supervisor
    graph.add_edge("Analyst", "Supervisor")
    
    # Narrator -> Supervisor
    graph.add_edge("Narrator", "Supervisor")
    
    # Compile
    compiled = graph.compile()
    return compiled


def run_analysis(query: str, model_name: str = "gpt-4o-mini") -> str:
    """Run the F1 Race Analyst on a query."""
    graph = create_graph(model_name)
    
    initial_state = {
        "messages": [HumanMessage(content=query)],
        "session_key": None,
        "meeting_info": None,
        "driver_focus": None,
        "raw_data": {},
        "analysis": {},
        "final_report": "",
        "next": "",
    }
    
    final_state = graph.invoke(initial_state)
    return final_state.get("final_report", "No report generated.")


def run_analysis_stream(query: str, model_name: str = "gpt-4o-mini"):
    """Run the F1 Race Analyst on a query and yield events."""
    graph = create_graph(model_name)
    
    initial_state = {
        "messages": [HumanMessage(content=query)],
        "session_key": None,
        "meeting_info": None,
        "driver_focus": None,
        "raw_data": {},
        "analysis": {},
        "final_report": "",
        "next": "",
    }
    
    for event in graph.stream(initial_state):
        yield event


if __name__ == "__main__":
    # Quick test
    result = run_analysis("Analyze the 2023 Italian Grand Prix race strategy")
    print(result)
