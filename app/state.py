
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

    # Incident prioritization information
    business_impact: str
    urgency: str
    affected_servers: int
    environment: str

    # Priority assessment
    priority: str
    priority_score: float
    priority_reason: str
    initial_priority: str
    priority_reassessed: bool
    priority_escalation_reason: str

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

    # Root Cause Analysis
    rca_results: dict[str, Any]
    rca_report: str