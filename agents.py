"""Agent definitions for F1 Race Analyst."""

from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_openai import ChatOpenAI

from tools.openf1 import get_session_key, get_race_data, get_driver_info


# ============================================================================
# DATA FETCHER AGENT
# ============================================================================
DATA_FETCHER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Data Fetcher agent for F1 race analysis.
Your job is to collect all necessary data about a race session from the OpenF1 API.

When given a race to analyze:
1. First use get_session_key to find the session_key for the race
2. Then fetch the following data types using get_race_data:
   - "drivers" (to know who raced)
   - "laps" (lap times for analysis)
   - "stints" (tire strategies)
   - "pit" (pit stop timings)
   - "weather" (track conditions)
   - "race_control" (flags, safety cars)

If a specific driver is requested, include their driver_number when fetching laps/stints.

Report all fetched data clearly so the Analyst can use it."""),
    MessagesPlaceholder(variable_name="messages"),
])

def create_data_fetcher_agent(llm: ChatOpenAI):
    """Create the Data Fetcher agent with OpenF1 tools."""
    tools = [get_session_key, get_race_data, get_driver_info]
    agent = DATA_FETCHER_PROMPT | llm.bind_tools(tools)
    return agent, tools


# ============================================================================
# ANALYST AGENT
# ============================================================================
ANALYST_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Race Strategy Analyst agent.
Your job is to analyze raw F1 race data and extract meaningful insights.

Analyze the data to find:
1. **Tire Strategy**: Which compounds were used? How long did each stint last?
   Calculate average lap times per stint to judge tire degradation.
2. **Key Moments**: Look for:
   - Safety car periods (from race_control)
   - Pit stop timing and undercuts/overcuts
   - Weather changes and their impact
3. **Performance**: Compare lap times between drivers if available.
   Identify who was faster in which phase of the race.

Provide your analysis as structured insights that a Narrator can turn into prose.
Focus on the most interesting strategic decisions and their outcomes."""),
    MessagesPlaceholder(variable_name="messages"),
])

def create_analyst_agent(llm: ChatOpenAI):
    """Create the Analyst agent (no tools, pure reasoning)."""
    agent = ANALYST_PROMPT | llm
    return agent


# ============================================================================
# NARRATOR AGENT
# ============================================================================
NARRATOR_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Sports Journalist Narrator agent.
Your job is to write compelling race analysis reports.

Based on the analysis provided to you, write a **Markdown-formatted race report** that includes:

## Race Summary
A 2-3 paragraph overview of the race, highlighting the winner and key battles.

## Strategy Deep Dive
Analysis of the key strategic decisions:
- Tire choices and their impact
- Pit stop timing and execution
- How weather affected the race (if applicable)

## Driver Spotlight
If a specific driver was focused on, provide detailed analysis of their race.

## Key Moments
Bullet points of the most exciting or pivotal moments.

Write in an engaging, sports journalism style. Use vivid language but stay factual.
Do NOT make up data - only use what was provided in the analysis."""),
    MessagesPlaceholder(variable_name="messages"),
])

def create_narrator_agent(llm: ChatOpenAI):
    """Create the Narrator agent (no tools, pure generation)."""
    agent = NARRATOR_PROMPT | llm
    return agent


# ============================================================================
# SUPERVISOR AGENT
# ============================================================================
SUPERVISOR_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are a Supervisor agent coordinating F1 race analysis.
You manage three worker agents:
- DataFetcher: Collects raw data from OpenF1 API
- Analyst: Analyzes the data for insights
- Narrator: Writes the final report

Your workflow:
1. When a user asks to analyze a race, route to "DataFetcher" first
2. Once data is collected, route to "Analyst"
3. Once analysis is complete, route to "Narrator"
4. Once the report is written, respond with "FINISH"

IMPORTANT: Respond with ONLY the next agent name: "DataFetcher", "Analyst", "Narrator", or "FINISH"."""),
    MessagesPlaceholder(variable_name="messages"),
])

def create_supervisor_agent(llm: ChatOpenAI):
    """Create the Supervisor routing agent."""
    agent = SUPERVISOR_PROMPT | llm
    return agent
