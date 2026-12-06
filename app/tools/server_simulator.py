
from datetime import datetime, timedelta


# Simulated Windows server data
SERVER_SCENARIOS = {

    "HEALTHY": {
        "status": "reachable",
        "cpu_usage": 35,
        "memory_usage": 55,
        "disk_usage": 65,
        "logs": []
    },

    "HIGH_CPU": {
        "status": "reachable",
        "cpu_usage": 96,
        "memory_usage": 62,
        "disk_usage": 70,
        "logs": [
            {
                "event_id": 1001,
                "level": "Error",
                "source": "Windows System",
                "message": "High CPU utilization detected."
            },
            {
                "event_id": 1002,
                "level": "Warning",
                "source": "Application",
                "message": "Application response time is increasing."
            }
        ]
    },

    "HIGH_MEMORY": {
        "status": "reachable",
        "cpu_usage": 45,
        "memory_usage": 96,
        "disk_usage": 70,
        "logs": [
            {
                "event_id": 2001,
                "level": "Warning",
                "source": "Windows System",
                "message": "Memory utilization is critically high."
            }
        ]
    },

    "DISK_FULL": {
        "status": "reachable",
        "cpu_usage": 40,
        "memory_usage": 60,
        "disk_usage": 98,
        "logs": [
            {
                "event_id": 3001,
                "level": "Error",
                "source": "Disk",
                "message": "Disk space is critically low."
            }
        ]
    },

    "UNREACHABLE": {
        "status": "unreachable",
        "cpu_usage": None,
        "memory_usage": None,
        "disk_usage": None,
        "logs": []
    }
}


def get_server_data(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """
    Return simulated diagnostic data.

    Server name and scenario are independent.
    """

    server_name = server_name.strip()
    scenario = scenario.strip().upper()

    if not server_name:
        raise ValueError("Server name cannot be empty.")

    if scenario not in SERVER_SCENARIOS:
        raise ValueError(
            f"Invalid scenario: {scenario}. "
            f"Choose from: {list(SERVER_SCENARIOS.keys())}"
        )

    data = SERVER_SCENARIOS[scenario]

    return {
        "server_name": server_name,
        "scenario": scenario,
        "timestamp": datetime.now().isoformat(),
        **data
    }


def get_simulated_server_logs(
    server_name: str,
    scenario: str = "HEALTHY"
) -> list:
    """
    Return simulated recent server event logs.
    """

    server_data = get_server_data(server_name, scenario)

    logs = []

    for event in server_data["logs"]:
        log = event.copy()

        log["time_created"] = (
            datetime.now() - timedelta(minutes=10)
        ).isoformat()

        logs.append(log)

    return logs
