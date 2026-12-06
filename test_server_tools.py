
from app.tools.server_tools import (
    check_server_status,
    check_server_resources,
    get_server_logs
)

server_name = "SERVER-HIGH-CPU"

print("\n========== SERVER STATUS ==========")
print(
    check_server_status.invoke({
        "server_name": server_name
    })
)

print("\n========== SERVER RESOURCES ==========")
print(
    check_server_resources.invoke({
        "server_name": server_name
    })
)

print("\n========== SERVER LOGS ==========")
print(
    get_server_logs.invoke({
        "server_name": server_name
    })
)
