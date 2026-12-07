
from langgraph.graph import StateGraph, START, END

from app.state import AgentState

# ==================================
# IMPORT INCIDENT PROCESSING NODES
# ==================================

from app.nodes import (
    receive_request,
    prioritize_incident_node,
    reassess_priority_node,
    classify_incident_node,
    parallel_diagnostics_node,
    analyze_diagnostics_node,
    parallel_rca_diagnostics_node,
    root_cause_analysis_node,
    diagnostic_decision_node,
    process_other_issue_node
)

# ==================================
# IMPORT HITL NODES
# ==================================

from app.hitl import (
    human_approval_node,
    route_after_approval,
    execute_remediation_node
)

# ==================================
# IMPORT ROUTING FUNCTIONS
# ==================================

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

# Initial incident prioritization

builder.add_node(
    "prioritize_incident",
    prioritize_incident_node
)

# Dynamic priority reassessment

builder.add_node(
    "reassess_priority",
    reassess_priority_node
)

# Incident classification

builder.add_node(
    "classify_incident",
    classify_incident_node
)


# ==================================
# SERVER DIAGNOSTIC NODES
# ==================================

builder.add_node(
    "parallel_diagnostics",
    parallel_diagnostics_node
)

builder.add_node(
    "analyze_diagnostics",
    analyze_diagnostics_node
)


# ==================================
# ROOT CAUSE ANALYSIS NODES
# ==================================

builder.add_node(
    "parallel_rca_diagnostics",
    parallel_rca_diagnostics_node
)

builder.add_node(
    "root_cause_analysis",
    root_cause_analysis_node
)


# ==================================
# DIAGNOSTIC DECISION
# ==================================

builder.add_node(
    "diagnostic_decision",
    diagnostic_decision_node
)


# ==================================
# OTHER INCIDENT PROCESSING
# ==================================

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


# ==================================
# HUMAN-IN-THE-LOOP WORKFLOW
# ==================================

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
    "prioritize_incident"
)

builder.add_edge(
    "prioritize_incident",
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


# ==================================
# 6. ROOT CAUSE ANALYSIS WORKFLOW
# ==================================

builder.add_edge(
    "analyze_diagnostics",
    "parallel_rca_diagnostics"
)

builder.add_edge(
    "parallel_rca_diagnostics",
    "root_cause_analysis"
)


# ==================================
# 7. PRIORITY REASSESSMENT
# ==================================

builder.add_edge(
    "root_cause_analysis",
    "reassess_priority"
)

builder.add_edge(
    "reassess_priority",
    "diagnostic_decision"
)


# ==================================
# 8. DIAGNOSTIC DECISION ROUTING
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
# 9. HUMAN APPROVAL ROUTING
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
# 10. REMEDIATION WORKFLOW
# ==================================

builder.add_edge(
    "execute_remediation",
    END
)


# ==================================
# 11. OTHER INCIDENT PATHS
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
# 12. GRAPH COMPILATION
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
