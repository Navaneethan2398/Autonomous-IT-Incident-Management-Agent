
from app.state import AgentState


# ==================================
# 1. Incident Classification Routing
# ==================================

def route_incident(state: AgentState) -> str:
    """
    Routes an incident based on its classified issue type.

    Possible values:
        server
        application
        network
        general
    """

    issue_type = state.get("issue_type", "general")

    if issue_type == "server":
        return "server"

    elif issue_type == "application":
        return "application"

    elif issue_type == "network":
        return "network"

    return "general"


# ==================================
# 2. Diagnostic Decision Routing
# ==================================

def route_after_diagnostics(state: AgentState) -> str:
    """
    Determines whether human approval is required.

    If remediation is required:
        Route to human approval.

    Otherwise:
        End the workflow.
    """

    remediation_required = state.get(
        "remediation_required",
        False
    )

    if remediation_required:
        return "approval"

    return "stop"
