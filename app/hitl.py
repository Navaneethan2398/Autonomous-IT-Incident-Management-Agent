
from langgraph.types import interrupt

from app.state import AgentState


# ==================================
# 1. Human Approval Node
# ==================================

def human_approval_node(state: AgentState) -> dict:
    """Pause the graph and request human approval."""

    print("\n========== HUMAN APPROVAL REQUIRED ==========")

    proposed_action = state.get("proposed_action", "")

    approval_request = {
        "incident_id": state["incident_id"],
        "server_name": state["server_name"],
        "proposed_action": proposed_action,
        "message": "Do you approve this simulated diagnostic action?",
    }

    # Pause the graph until a human decision is received.
    human_decision = interrupt(approval_request)

    approved = (
        isinstance(human_decision, dict)
        and human_decision.get("approved") is True
    )

    approval_status = "approved" if approved else "rejected"

    print(f"Human decision: {approval_status}")

    # Add approval decision to the existing incident report.
    final_response = state.get("final_response", "")

    approval_summary = (
        f"\n\n========== HUMAN APPROVAL SUMMARY ==========\n"
        f"Approval Status: {approval_status.upper()}\n"
        f"Proposed Action: {proposed_action}\n"
        f"Remediation Status: "
        f"{'Pending execution' if approved else 'NOT EXECUTED'}\n"
    )

    return {
        "approval_status": approval_status,
        "final_response": final_response + approval_summary
    }


# ==================================
# 2. Approval Routing
# ==================================

def route_after_approval(state: AgentState) -> str:
    """Execute only when human approval is granted."""

    if state.get("approval_status") == "approved":
        return "execute"

    return "stop"


# ==================================
# 3. Execute Approved Simulation
# ==================================

def execute_remediation_node(state: AgentState) -> dict:
    """
    Simulate the approved diagnostic action.
    Does not perform any real server operation.
    """

    server_name = state["server_name"]
    proposed_action = state.get("proposed_action", "")

    print("\n========== EXECUTING APPROVED SIMULATION ==========")

    # Safety check: execution requires explicit approval.
    if state.get("approval_status") != "approved":

        result = (
            "SIMULATION NOT EXECUTED: Human approval was not granted."
        )

        print(result)

        return {
            "remediation_result": result,
            "final_response": (
                state.get("final_response", "") + "\n" + result
            )
        }

    # Safety check: an action must have been proposed.
    if not proposed_action:

        result = (
            "SIMULATION NOT EXECUTED: No proposed action was provided."
        )

        print(result)

        return {
            "remediation_result": result,
            "final_response": (
                state.get("final_response", "") + "\n" + result
            )
        }

    print(f"Server: {server_name}")
    print(f"Approved action: {proposed_action}")

    # Simulate the approved action only.
    remediation_result = (
        f"SIMULATION SUCCESS: The approved action '{proposed_action}' "
        f"was simulated for server {server_name}. "
        "No real server changes were made."
    )

    print(remediation_result)

    return {
        "remediation_result": remediation_result,
        "final_response": (
            state.get("final_response", "")
            + "\n\n========== REMEDIATION RESULT ==========\n"
            + remediation_result
        )
    }
