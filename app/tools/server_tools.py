
from langchain_core.tools import tool

from app.tools.server_simulator import (
    get_server_data,
    get_simulated_server_logs
)


@tool
def check_server_status(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """Check the simulated availability of a server."""

    data = get_server_data(server_name, scenario)

    return {
        "server_name": server_name,
        "status": data["status"],
        "scenario": data["scenario"],
        "message": (
            "Server is reachable."
            if data["status"] == "reachable"
            else "Server is unreachable."
        )
    }


@tool
def check_server_resources(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """Retrieve simulated CPU, memory and disk usage."""

    data = get_server_data(server_name, scenario)

    return {
        "server_name": server_name,
        "cpu_usage": data["cpu_usage"],
        "memory_usage": data["memory_usage"],
        "disk_usage": data["disk_usage"],
        "scenario": data["scenario"]
    }


@tool
def get_server_logs(
    server_name: str,
    scenario: str = "HEALTHY"
) -> list:
    """Retrieve simulated recent Windows event logs."""

    return get_simulated_server_logs(server_name, scenario)
