
from langgraph.graph import StateGraph, START, END

from app.state import AgentState

# Import incident processing nodes
from app.nodes import (
    receive_request,
    classify_incident_node,
    parallel_diagnostics_node,
    analyze_diagnostics_node,
    diagnostic_decision_node,
    process_other_issue_node
)

# Import HITL nodes and routing
from app.hitl import (
    human_approval_node,
    route_after_approval,
    execute_remediation_node
)

# Import routing functions
from app.routing import (
    route_incident,
    route_after_diagnostics
)


# ==================================
# 1. CREATE GRAPH
# ==================================

builder = StateGraph(AgentState)


# ==================================
# 2. REGISTER NODES
# ==================================

# Incident intake
builder.add_node(
    "receive_request",
    receive_request
)

# Incident classification
builder.add_node(
    "classify_incident",
    classify_incident_node
)

# Server diagnostic workflow
builder.add_node(
    "parallel_diagnostics",
    parallel_diagnostics_node
)

builder.add_node(
    "analyze_diagnostics",
    analyze_diagnostics_node
)

builder.add_node(
    "diagnostic_decision",
    diagnostic_decision_node
)

# Other incident processing
builder.add_node(
    "process_application_issue",
    process_other_issue_node
)

builder.add_node(
    "process_network_issue",
    process_other_issue_node
)

builder.add_node(
    "process_general_issue",
    process_other_issue_node
)

# Human-in-the-loop workflow
builder.add_node(
    "human_approval",
    human_approval_node
)

builder.add_node(
    "execute_remediation",
    execute_remediation_node
)


# ==================================
# 3. DEFINE STARTING POINT
# ==================================

builder.add_edge(
    START,
    "receive_request"
)

builder.add_edge(
    "receive_request",
    "classify_incident"
)


# ==================================
# 4. INCIDENT CLASSIFICATION ROUTING
# ==================================

builder.add_conditional_edges(
    "classify_incident",
    route_incident,
    {
        "server": "parallel_diagnostics",
        "application": "process_application_issue",
        "network": "process_network_issue",
        "general": "process_general_issue"
    }
)


# ==================================
# 5. SERVER DIAGNOSTIC WORKFLOW
# ==================================

builder.add_edge(
    "parallel_diagnostics",
    "analyze_diagnostics"
)

builder.add_edge(
    "analyze_diagnostics",
    "diagnostic_decision"
)


# ==================================
# 6. DIAGNOSTIC DECISION ROUTING
# ==================================

builder.add_conditional_edges(
    "diagnostic_decision",
    route_after_diagnostics,
    {
        "approval": "human_approval",
        "stop": END
    }
)


# ==================================
# 7. HUMAN APPROVAL ROUTING
# ==================================

builder.add_conditional_edges(
    "human_approval",
    route_after_approval,
    {
        "execute": "execute_remediation",
        "stop": END
    }
)


# ==================================
# 8. REMEDIATION WORKFLOW
# ==================================

builder.add_edge(
    "execute_remediation",
    END
)


# ==================================
# 9. OTHER INCIDENT PATHS
# ==================================

builder.add_edge(
    "process_application_issue",
    END
)

builder.add_edge(
    "process_network_issue",
    END
)

builder.add_edge(
    "process_general_issue",
    END
)


# ==================================
# 10. GRAPH COMPILATION
# ==================================

def create_graph(checkpointer):

    """
    Compiles the LangGraph workflow.

    Args:
        checkpointer:
            PostgreSQL checkpointer used to persist
            and recover incident workflow states.

    Returns:
        Compiled LangGraph application.
    """

    compiled_graph = builder.compile(
        checkpointer=checkpointer
    )

    return compiled_graph


print(
    "Incident Management HITL Graph "
    "Compiled Successfully!"
)
