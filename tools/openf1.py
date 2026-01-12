"""OpenF1 API tools for fetching race data."""

import httpx
from typing import Optional
from langchain_core.tools import tool

from config import OPENF1_BASE_URL, ENDPOINTS


@tool
def get_session_key(year: int, location: str, session_type: str = "Race") -> dict:
    """
    Find the session key for a specific Grand Prix.
    
    Args:
        year: The year of the race (e.g., 2023)
        location: The location/country name (e.g., "Italy", "Monza", "Netherlands")
        session_type: Type of session - "Race", "Qualifying", "Practice 1", etc.
    
    Returns:
        dict with session_key and metadata, or error message
    """
    url = f"{OPENF1_BASE_URL}{ENDPOINTS['sessions']}"
    params = {
        "year": year,
        "session_type": session_type,
    }
    
    try:
        transport = httpx.HTTPTransport(retries=3)
        with httpx.Client(timeout=30.0, transport=transport) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            sessions = response.json()
            
            # Filter by location (case-insensitive partial match)
            location_lower = location.lower()
            matching = [
                s for s in sessions
                if location_lower in s.get("location", "").lower()
                or location_lower in s.get("country_name", "").lower()
                or location_lower in s.get("circuit_short_name", "").lower()
            ]
            
            if not matching:
                return {"error": f"No {session_type} session found for {location} in {year}"}
            
            session = matching[0]
            return {
                "session_key": session["session_key"],
                "meeting_key": session["meeting_key"],
                "session_name": session.get("session_name", session_type),
                "location": session.get("location", ""),
                "country": session.get("country_name", ""),
                "date_start": session.get("date_start", ""),
            }
    except httpx.HTTPError as e:
        return {"error": f"API request failed: {str(e)}"}


@tool
def get_race_data(session_key: int, data_type: str, driver_number: Optional[int] = None) -> list:
    """
    Fetch specific race data from OpenF1 API.
    
    Args:
        session_key: The session key from get_session_key
        data_type: One of: "laps", "stints", "pit", "weather", "team_radio", 
                   "race_control", "intervals", "drivers"
        driver_number: Optional driver number to filter results (e.g., 1 for Verstappen)
    
    Returns:
        List of data records, or error dict
    """
    if data_type not in ENDPOINTS:
        return [{"error": f"Unknown data type: {data_type}. Valid: {list(ENDPOINTS.keys())}"}]
    
    url = f"{OPENF1_BASE_URL}{ENDPOINTS[data_type]}"
    params = {"session_key": session_key}
    
    if driver_number is not None and data_type in ["laps", "stints", "pit", "team_radio", "car_data"]:
        params["driver_number"] = driver_number
    
    try:
        transport = httpx.HTTPTransport(retries=3)
        with httpx.Client(timeout=60.0, transport=transport) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            # Limit results for very large datasets
            if len(data) > 500:
                return data[:500]  # Return first 500 to avoid overwhelming context
            return data
    except httpx.HTTPError as e:
        return [{"error": f"API request failed: {str(e)}"}]


@tool
def get_driver_info(session_key: int) -> list:
    """
    Get all drivers participating in a session.
    
    Args:
        session_key: The session key
    
    Returns:
        List of driver info dicts with driver_number, name, team
    """
    url = f"{OPENF1_BASE_URL}{ENDPOINTS['drivers']}"
    params = {"session_key": session_key}
    
    try:
        transport = httpx.HTTPTransport(retries=3)
        with httpx.Client(timeout=30.0, transport=transport) as client:
            response = client.get(url, params=params)
            response.raise_for_status()
            drivers = response.json()
            
            # Deduplicate by driver_number (API may return duplicates)
            seen = set()
            unique_drivers = []
            for d in drivers:
                num = d.get("driver_number")
                if num not in seen:
                    seen.add(num)
                    unique_drivers.append({
                        "driver_number": num,
                        "name": d.get("full_name", d.get("name_acronym", "Unknown")),
                        "team": d.get("team_name", "Unknown"),
                        "acronym": d.get("name_acronym", ""),
                    })
            return unique_drivers
    except httpx.HTTPError as e:
        return [{"error": f"API request failed: {str(e)}"}]
