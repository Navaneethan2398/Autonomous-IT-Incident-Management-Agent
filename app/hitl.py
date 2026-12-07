
from langgraph.types import interrupt
from app.state import AgentState


# --------------------------------------------------
# 1. HUMAN APPROVAL NODE
# --------------------------------------------------

def human_approval_node(state: AgentState) -> dict:
    """
    Pause the LangGraph workflow and request human approval
    before executing the proposed remediation action.
    """

    proposed_action = state.get("proposed_action", "")

    approval_request = {
        "incident_id": state["incident_id"],
        "server_name": state["server_name"],
        "initial_priority": state.get(
            "initial_priority",
            state.get("priority", "Unknown")
        ),
        "updated_priority": state.get("priority", "Unknown"),
        "priority_score": state.get("priority_score", "N/A"),
        "priority_escalation_reason": state.get(
            "priority_escalation_reason",
            "Not available"
        ),
        "proposed_action": proposed_action,
        "message": "Do you approve this simulated remediation action?"
    }

    # Pause workflow and wait for human decision
    human_decision = interrupt(approval_request)

    # Validate human decision
    approved = (
        isinstance(human_decision, dict)
        and human_decision.get("approved") is True
    )

    approval_status = "approved" if approved else "rejected"

    print(f"\nHuman decision: {approval_status.upper()}")

    # Append approval information only once
    final_response = state.get("final_response", "")

    approval_summary = (
        "\n\n========== HUMAN APPROVAL ==========\n"
        f"Approval Status: {approval_status.upper()}\n"
        f"Proposed Action: {proposed_action}\n"
    )

    if not approved:
        approval_summary += (
            "Remediation Status: NOT EXECUTED\n"
            "Reason: Human approval was not granted.\n"
        )

    return {
        "approval_status": approval_status,
        "final_response": final_response + approval_summary
    }


# --------------------------------------------------
# 2. ROUTE AFTER HUMAN APPROVAL
# --------------------------------------------------

def route_after_approval(state: AgentState) -> str:
    """
    Route to remediation only when human approval is granted.
    """

    if state.get("approval_status") == "approved":
        return "execute"

    return "stop"


# --------------------------------------------------
# 3. EXECUTE SIMULATED REMEDIATION
# --------------------------------------------------

def execute_remediation_node(state: AgentState) -> dict:
    """
    Execute a simulated remediation action only after
    receiving explicit human approval.

    No real server changes are performed.
    """

    server_name = state.get("server_name", "Unknown")
    proposed_action = state.get("proposed_action", "")

    print("\n========== EXECUTING APPROVED SIMULATION ==========")

    # Safety check 1: Verify human approval
    if state.get("approval_status") != "approved":

        remediation_result = (
            "SIMULATION NOT EXECUTED: "
            "Human approval was not granted."
        )

    # Safety check 2: Verify proposed action exists
    elif not proposed_action:

        remediation_result = (
            "SIMULATION NOT EXECUTED: "
            "No proposed remediation action was provided."
        )

    else:

        print(f"Server: {server_name}")
        print(f"Approved action: {proposed_action}")

        remediation_result = (
            f"SIMULATION SUCCESS: The approved action "
            f"'{proposed_action}' was simulated for server "
            f"{server_name}. No real server changes were made."
        )

    print(remediation_result)

    # Append remediation result only once
    final_response = state.get("final_response", "")

    remediation_summary = (
        "\n\n========== REMEDIATION RESULT ==========\n"
    )

    if remediation_result.startswith("SIMULATION SUCCESS"):
        remediation_summary += (
            "Remediation Status: COMPLETED (SIMULATED)\n"
        )
    else:
        remediation_summary += (
            "Remediation Status: NOT EXECUTED\n"
        )

    remediation_summary += remediation_result

    return {
        "remediation_result": remediation_result,
        "final_response": final_response + remediation_summary
    }
