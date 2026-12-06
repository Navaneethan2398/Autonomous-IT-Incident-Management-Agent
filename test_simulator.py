
from app.tools.server_simulator import (
    get_server_data,
    get_simulated_server_logs
)

server_name = "SERVER91"

scenarios = [
    "HEALTHY",
    "HIGH_CPU",
    "HIGH_MEMORY",
    "DISK_FULL",
    "UNREACHABLE"
]

for scenario in scenarios:

    print(f"\n========== {scenario} ==========")

    data = get_server_data(server_name, scenario)

    print("Server:", data["server_name"])
    print("Scenario:", data["scenario"])
    print("Status:", data["status"])
    print("CPU:", data["cpu_usage"])
    print("Memory:", data["memory_usage"])
    print("Disk:", data["disk_usage"])

    logs = get_simulated_server_logs(server_name, scenario)

    print("Logs:", logs)
