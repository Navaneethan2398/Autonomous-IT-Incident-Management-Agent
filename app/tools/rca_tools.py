
from datetime import datetime, timedelta
from langchain_core.tools import tool


def get_timestamp(minutes_ago: int) -> str:
    return (
        datetime.now() - timedelta(minutes=minutes_ago)
    ).isoformat()


# ==========================================
# SIMULATED RCA EVIDENCE
# ==========================================

RCA_SCENARIOS = {

    "HEALTHY": {
        "windows_events": [],
        "service_failures": [],
        "resource_history": [
            {"time": get_timestamp(60), "cpu": 30, "memory": 50, "disk": 64},
            {"time": get_timestamp(30), "cpu": 32, "memory": 52, "disk": 65},
            {"time": get_timestamp(0), "cpu": 35, "memory": 55, "disk": 65}
        ],
        "service_dependencies": []
    },

    "HIGH_CPU": {
        "windows_events": [
            {
                "event_id": 1001,
                "level": "Error",
                "source": "Windows System",
                "message": "Sustained high CPU utilization detected."
            },
            {
                "event_id": 1002,
                "level": "Warning",
                "source": "Application",
                "message": "Application response time is increasing."
            }
        ],
        "service_failures": [
            {
                "service_name": "ApplicationService",
                "status": "Running",
                "failure": "Repeated application timeout warnings",
                "time": get_timestamp(15)
            }
        ],
        "resource_history": [
            {"time": get_timestamp(60), "cpu": 45, "memory": 60, "disk": 70},
            {"time": get_timestamp(30), "cpu": 75, "memory": 61, "disk": 70},
            {"time": get_timestamp(0), "cpu": 96, "memory": 62, "disk": 70}
        ],
        "service_dependencies": [
            {
                "service": "ApplicationService",
                "depends_on": ["Windows Event Log", "RPC"]
            }
        ]
    },

    "HIGH_MEMORY": {
        "windows_events": [
            {
                "event_id": 2001,
                "level": "Warning",
                "source": "Windows System",
                "message": "Memory utilization is critically high."
            }
        ],
        "service_failures": [
            {
                "service_name": "ApplicationService",
                "status": "Running",
                "failure": "Possible memory pressure; service failure not confirmed",
                "time": get_timestamp(20)
            }
        ],
        "resource_history": [
            {"time": get_timestamp(60), "cpu": 40, "memory": 65, "disk": 70},
            {"time": get_timestamp(30), "cpu": 43, "memory": 82, "disk": 70},
            {"time": get_timestamp(0), "cpu": 45, "memory": 96, "disk": 70}
        ],
        "service_dependencies": [
            {
                "service": "ApplicationService",
                "depends_on": ["RPC", "Windows Event Log"]
            }
        ]
    },

    "DISK_FULL": {
        "windows_events": [
            {
                "event_id": 3001,
                "level": "Error",
                "source": "Disk",
                "message": "Disk space is critically low."
            },
            {
                "event_id": 55,
                "level": "Warning",
                "source": "Ntfs",
                "message": "File system warning reported."
            }
        ],
        "service_failures": [
            {
                "service_name": "BackupService",
                "status": "Stopped",
                "failure": "Backup operation failed; possible storage-related issue",
                "time": get_timestamp(15)
            }
        ],
        "resource_history": [
            {"time": get_timestamp(60), "cpu": 35, "memory": 55, "disk": 72},
            {"time": get_timestamp(30), "cpu": 38, "memory": 58, "disk": 86},
            {"time": get_timestamp(0), "cpu": 40, "memory": 60, "disk": 98}
        ],
        "service_dependencies": [
            {
                "service": "BackupService",
                "depends_on": ["Volume Shadow Copy", "RPC"]
            },
            {
                "service": "Volume Shadow Copy",
                "depends_on": ["COM+ Event System", "RPC"]
            }
        ]
    },

    "UNREACHABLE": {
        "windows_events": [],
        "service_failures": [],
        "resource_history": [],
        "service_dependencies": []
    }
}


def get_rca_scenario(scenario: str) -> dict:
    scenario = scenario.strip().upper()

    if scenario not in RCA_SCENARIOS:
        raise ValueError(f"Unsupported RCA scenario: {scenario}")

    return RCA_SCENARIOS[scenario]


# ==========================================
# TOOL 1: RELATED WINDOWS EVENTS
# ==========================================

@tool
def get_related_windows_events(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """Retrieve simulated Windows events related to the incident."""

    data = get_rca_scenario(scenario)

    return {
        "server_name": server_name,
        "events": data["windows_events"]
    }


# ==========================================
# TOOL 2: RECENT SERVICE FAILURES
# ==========================================

@tool
def get_recent_service_failures(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """Retrieve simulated recent Windows service failure information."""

    data = get_rca_scenario(scenario)

    return {
        "server_name": server_name,
        "service_failures": data["service_failures"]
    }


# ==========================================
# TOOL 3: RESOURCE UTILIZATION HISTORY
# ==========================================

@tool
def get_resource_utilization_history(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """Retrieve simulated historical CPU, memory and disk utilization."""

    data = get_rca_scenario(scenario)

    return {
        "server_name": server_name,
        "history": data["resource_history"]
    }


# ==========================================
# TOOL 4: SERVICE DEPENDENCIES
# ==========================================

@tool
def get_service_dependencies(
    server_name: str,
    scenario: str = "HEALTHY"
) -> dict:
    """Retrieve simulated Windows service dependency relationships."""

    data = get_rca_scenario(scenario)

    return {
        "server_name": server_name,
        "dependencies": data["service_dependencies"]
    }