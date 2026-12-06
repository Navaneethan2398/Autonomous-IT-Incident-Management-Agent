
from typing import TypedDict, Annotated, Any
from langgraph.graph.message import add_messages


class AgentState(TypedDict):

    # Incident information
    message: str
    incident_id: str
    issue_type: str
    server_name: str

    # Simulator input
    scenario: str

    # Diagnostic information
    tool_result: str
    diagnostic_results: dict[str, Any]
    messages: Annotated[list, add_messages]

    # Diagnostic decisions
    remediation_required: bool
    connectivity_investigation_required: bool
    proposed_action: str

    # Human approval
    approval_status: str

    # Remediation
    remediation_result: str

    # Final response
    final_response: str
