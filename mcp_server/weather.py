import httpx
import logging
from typing import Any, Dict, List, Optional
from mcp.types import TextContent, EmbeddedResource, ImageContent, Tool

# Constants
NWS_API_BASE = "https://api.weather.gov"
USER_AGENT = "weather-app/1.0"

class Weather:
    def __init__(self):
        self.client = httpx.AsyncClient(
            headers={"User-Agent": USER_AGENT},
            timeout=30.0
        )
        self.logger = logging.getLogger("weather")

    async def make_request(self, url: str) -> Dict[str, Any]:
        self.logger.info(f"Making request to: {url}")
        try:
            response = await self.client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            self.logger.error(f"Request failed: {e}")
            raise RuntimeError(f"Request failed: {e}")

    def format_alerts(self, alerts: List[Dict[str, Any]]) -> str:
        if not alerts:
            return "No active alerts found."

        result = []
        for alert in alerts:
            props = alert.get("properties", {})
            result.append(
                f"Event: {props.get('event')}\n"
                f"Area: {props.get('areaDesc')}\n"
                f"Severity: {props.get('severity')}\n"
                f"Status: {props.get('status')}\n"
                f"Headline: {props.get('headline')}\n"
                "---\n"
            )
        return "".join(result)

    def format_forecast(self, periods: List[Dict[str, Any]]) -> str:
        if not periods:
            return "No forecast data available."

        result = []
        for period in periods:
            result.append(
                f"Name: {period.get('name')}\n"
                f"Temperature: {period.get('temperature')}°{period.get('temperatureUnit')}\n"
                f"Wind: {period.get('windSpeed')} {period.get('windDirection')}\n"
                f"Forecast: {period.get('shortForecast')}\n"
                "---\n"
            )
        return "".join(result)

    async def get_alerts(self, state: str) -> str:
        self.logger.info(f"Received request for weather alerts in state: {state}")
        url = f"{NWS_API_BASE}/alerts/active?area={state}"
        
        try:
            data = await self.make_request(url)
            features = data.get("features", [])
            return self.format_alerts(features)
        except Exception as e:
            self.logger.error(f"Failed to fetch alerts: {e}")
            return "No alerts found or an error occurred."

    async def get_forecast(self, latitude: str, longitude: str) -> str:
        self.logger.info(f"Received coordinates: latitude = {latitude}, longitude = {longitude}")
        
        try:
            # Get points data first
            points_url = f"{NWS_API_BASE}/points/{latitude},{longitude}"
            points_data = await self.make_request(points_url)
            
            properties = points_data.get("properties", {})
            forecast_url = properties.get("forecast")
            
            if not forecast_url:
                return "No forecast URL found for these coordinates."
            
            # Get forecast data
            forecast_data = await self.make_request(forecast_url)
            periods = forecast_data.get("properties", {}).get("periods", [])
            
            return self.format_forecast(periods)
            
        except Exception as e:
            self.logger.error(f"Failed to fetch forecast: {e}")
            return "No forecast found or an error occurred."
