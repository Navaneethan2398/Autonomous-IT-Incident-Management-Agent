
import asyncio
import math

from app.llm import llm
from app.state import AgentState
from app.priority import calculate_priority

from app.tools.server_tools import (
    check_server_status,
    check_server_resources,
    get_server_logs
)

from app.tools.rca_tools import (
    get_related_windows_events,
    get_recent_service_failures,
    get_resource_utilization_history,
    get_service_dependencies
)

from app.utils.retry import invoke_with_retry


# ==================================
# HELPER: Safe LLM Invocation
# ==================================

async def safe_llm_call(prompt, operation_name):

    try:
        response = await llm.ainvoke(prompt)

        content = getattr(response, "content", None)

        if not isinstance(content, str) or not content.strip():
            raise ValueError("LLM returned an empty or invalid response")

        return {
            "status": "success",
            "content": content.strip(),
            "error": None
        }

    except asyncio.CancelledError:
        raise

    except Exception as e:

        error = f"{type(e).__name__}: {e}"

        print(f"{operation_name} failed: {error}")

        return {
            "status": "failed",
            "content": None,
            "error": error
        }


# ==================================
# HELPER: Validate Tool Response
# ==================================

def validate_tool_response(response):

    if not isinstance(response, dict):
        return False

    if response.get("status") != "success":
        return False

    if "result" not in response or response["result"] is None:
        return False

    return True


# ==================================
# NODE 1: Receive Incident
# ==================================

def receive_request(state: AgentState):

    print("\n========== INCIDENT RECEIVED ==========")

    print("Incident ID:", state.get("incident_id", "UNKNOWN"))
    print("Description:", state.get("message", ""))

    return {}


# ==========================================
# NODE 2: Intelligent Incident Prioritization
# ==========================================

def prioritize_incident_node(state: AgentState):

    print("\n========== INCIDENT PRIORITIZATION ==========")

    result = calculate_priority(
        business_impact=state["business_impact"],
        urgency=state["urgency"],
        affected_servers=state["affected_servers"],
        environment=state["environment"]
    )

    print("Business Impact:", state["business_impact"])
    print("Urgency:", state["urgency"])
    print("Affected Servers:", state["affected_servers"])
    print("Environment:", state["environment"])

    print("\nPriority Score:", result["priority_score"])
    print("Assigned Priority:", result["priority"])
    print("Reason:", result["priority_reason"])

    return {
        "priority": result["priority"],
        "priority_score": result["priority_score"],
        "priority_reason": result["priority_reason"]
    }

# ==================================
# NODE 3: Classify Incident
# ==================================

async def classify_incident_node(state: AgentState):

    print("\n========== CLASSIFYING INCIDENT ==========")

    prompt = f"""
    Classify the following IT incident into exactly one category:

    server
    application
    network
    general

    Incident:
    {state.get('message', '')}

    Return only one category name.
    Do not include explanations or punctuation.
    """

    result = await safe_llm_call(
        prompt,
        "Incident classification"
    )

    valid_categories = {
        "server",
        "application",
        "network",
        "general"
    }

    if result["status"] == "success":

        issue_type = result["content"].strip().lower()
        issue_type = issue_type.replace(".", "").strip()

        if issue_type not in valid_categories:
            print("Invalid classification. Using general.")
            issue_type = "general"

    else:

        print("Classification unavailable. Using general.")
        issue_type = "general"

    print("Classified Incident:", issue_type)

    return {
        "issue_type": issue_type
    }


# ==================================
# NODE 4: Parallel Server Diagnostics
# ==================================

async def parallel_diagnostics_node(state: AgentState):

    server_name = state.get("server_name", "")
    scenario = state.get("scenario", "HEALTHY")

    print("\n========== PARALLEL DIAGNOSTICS ==========")

    print("Server:", server_name)
    print("Scenario:", scenario)

    # Execute all diagnostic tools concurrently.
    tool_calls = await asyncio.gather(

        invoke_with_retry(
            check_server_status,
            {
                "server_name": server_name,
                "scenario": scenario
            },
            "Server Status"
        ),

        invoke_with_retry(
            check_server_resources,
            {
                "server_name": server_name,
                "scenario": scenario
            },
            "Server Resources"
        ),

        invoke_with_retry(
            get_server_logs,
            {
                "server_name": server_name,
                "scenario": scenario
            },
            "Server Logs"
        ),

        return_exceptions=True
    )

    tool_names = [
        "server_status",
        "server_resources",
        "server_logs"
    ]

    diagnostic_results = {}

    for tool_name, result in zip(tool_names, tool_calls):

        # Handle unexpected exceptions outside retry utility.
        if isinstance(result, BaseException):

            if isinstance(result, asyncio.CancelledError):
                raise result

            diagnostic_results[tool_name] = {
                "status": "failed",
                "result": None,
                "attempts": 0,
                "error": f"{type(result).__name__}: {result}"
            }

        else:
            diagnostic_results[tool_name] = result

    print("\n========== DIAGNOSTICS COMPLETED ==========")

    for tool_name, result in diagnostic_results.items():

        print(f"\n{tool_name}:")
        print(result)

    return {
        "diagnostic_results": diagnostic_results
    }


# ==================================
# NODE 5: Analyze Diagnostics
# ==================================

async def analyze_diagnostics_node(state: AgentState):

    print("\n========== ANALYZING DIAGNOSTICS ==========")

    results = state.get("diagnostic_results", {})

    if not isinstance(results, dict):

        return {
            "final_response": (
                "Diagnostic analysis unavailable. "
                "The diagnostic results have an invalid structure. "
                "Manual investigation is required."
            )
        }

    # Check which diagnostic tools succeeded.
    successful_tools = []
    failed_tools = []

    for tool_name, response in results.items():

        if validate_tool_response(response):
            successful_tools.append(tool_name)
        else:
            failed_tools.append(tool_name)

    diagnostics_complete = len(failed_tools) == 0

    prompt = f"""
    You are an IT infrastructure incident management assistant.

    Incident ID: {state.get('incident_id', 'UNKNOWN')}

    Incident Description:
    {state.get('message', '')}

    Server Name:
    {state.get('server_name', 'UNKNOWN')}

    Diagnostic Results:
    {results}

    Successful Diagnostic Tools:
    {successful_tools}

    Failed Diagnostic Tools:
    {failed_tools}

    Diagnostic Completeness:
    {diagnostics_complete}

    Analyze the available diagnostic information.

    Provide:

    1. Incident summary
    2. Server status
    3. Resource utilization analysis
    4. Important log findings
    5. Possible root cause
    6. Recommended next steps

    Important rules:

    - Separate confirmed findings from hypotheses.
    - Identify successful diagnostic checks.
    - Identify failed diagnostic checks.
    - Never assume failed checks returned normal values.
    - Do not invent missing information.
    - Do not claim an unconfirmed root cause.
    - If diagnostics are incomplete, clearly state this.
    - Do not treat missing metrics as zero.
    - Treat the supplied diagnostic data as mock data,
      not verified live server monitoring data.
    - Do not execute remediation actions.
    """

    llm_result = await safe_llm_call(
        prompt,
        "Diagnostic analysis"
    )

    if llm_result["status"] == "success":

        analysis = llm_result["content"]

    else:

        # Safe fallback if Groq is unavailable.
        analysis = (
            "AUTOMATED DIAGNOSTIC ANALYSIS UNAVAILABLE\n\n"
            "The LLM analysis could not be completed.\n"
            f"Error: {llm_result['error']}\n\n"
            f"Successful diagnostic tools: {successful_tools}\n"
            f"Failed diagnostic tools: {failed_tools}\n\n"
            "Please review the diagnostic results manually. "
            "No automated remediation has been performed."
        )

    print("\nIncident analysis completed.")

    return {
        "final_response": analysis
    }

# ==========================================
# NODE: Parallel RCA Evidence Collection
# ==========================================

async def parallel_rca_diagnostics_node(state: AgentState):

    print("\n========== RCA EVIDENCE COLLECTION ==========")

    server_name = state.get("server_name", "")
    scenario = state.get("scenario", "HEALTHY")

    tool_inputs = {
        "server_name": server_name,
        "scenario": scenario
    }

    tool_names = [
        "windows_events",
        "service_failures",
        "resource_history",
        "service_dependencies"
    ]

    tool_functions = [
        get_related_windows_events,
        get_recent_service_failures,
        get_resource_utilization_history,
        get_service_dependencies
    ]

    calls = await asyncio.gather(
        *[
            invoke_with_retry(
                tool_function,
                tool_inputs,
                tool_name.replace("_", " ").title()
            )
            for tool_function, tool_name in zip(
                tool_functions,
                tool_names
            )
        ],
        return_exceptions=True
    )

    rca_results = {}

    for tool_name, result in zip(tool_names, calls):

        if isinstance(result, BaseException):

            if isinstance(result, asyncio.CancelledError):
                raise result

            rca_results[tool_name] = {
                "status": "failed",
                "result": None,
                "attempts": 0,
                "error": f"{type(result).__name__}: {result}"
            }

        else:
            rca_results[tool_name] = result

    print("\n========== RCA EVIDENCE RESULTS ==========")

    for name, result in rca_results.items():
        print(f"\n{name}:")
        print(result)

    return {
        "rca_results": rca_results
    }


# ==========================================
# NODE: Root Cause Analysis Agent
# ==========================================

async def root_cause_analysis_node(state: AgentState):

    print("\n========== ROOT CAUSE ANALYSIS AGENT ==========")

    diagnostic_results = state.get("diagnostic_results", {})
    rca_results = state.get("rca_results", {})

    if not isinstance(rca_results, dict):
        rca_results = {}

    successful_tools = []
    failed_tools = []

    for tool_name, response in rca_results.items():

        if validate_tool_response(response):
            successful_tools.append(tool_name)
        else:
            failed_tools.append(tool_name)

    prompt = f"""
You are a senior Windows Server Root Cause Analysis engineer.

Analyze the incident using the supplied diagnostic and RCA evidence.

INCIDENT DETAILS
Incident ID: {state.get("incident_id", "UNKNOWN")}
Server: {state.get("server_name", "UNKNOWN")}
Description: {state.get("message", "")}
Scenario: {state.get("scenario", "UNKNOWN")}

EXISTING DIAGNOSTIC RESULTS
{diagnostic_results}

ADDITIONAL RCA EVIDENCE
{rca_results}

SUCCESSFUL RCA TOOLS
{successful_tools}

FAILED RCA TOOLS
{failed_tools}

Produce a structured Root Cause Analysis report with these sections:

1. Incident Overview
2. Confirmed Technical Evidence
   - Related Windows events
   - Recent service failures
   - Resource utilization history
   - Service dependencies
3. Resource Trend Analysis
4. Service Failure Analysis
5. Service Dependency Analysis
6. Root Cause Hypotheses
   - Hypothesis
   - Supporting evidence
   - Contradicting or missing evidence
   - Confidence: High, Moderate, or Low
7. Most Likely Root Cause
   - State clearly whether it is confirmed or unconfirmed.
8. Recommended Investigation Steps
9. Recommended Preventive Actions
10. Evidence Gaps and Limitations

STRICT RULES:

- Treat all supplied data as simulated mock data.
- Never claim that a simulated event or service failure is real.
- Do not invent events, service failures, resource values, or dependencies.
- A service dependency does not prove that the service caused the incident.
- A service failure occurring near an incident does not prove causation.
- Use resource history to identify trends, not just the latest value.
- Separate confirmed evidence from hypotheses.
- If RCA tools failed, explicitly identify the missing evidence.
- If evidence is insufficient, say root cause is undetermined.
- Never claim a root cause is confirmed without direct supporting evidence.
- Do not execute remediation.
- Do not recommend deleting files or restarting services without
  investigation and appropriate human approval.

Write a clear, professional incident RCA report.
"""

    result = await safe_llm_call(
        prompt,
        "Root Cause Analysis"
    )

    if result["status"] == "success":

        rca_report = result["content"]

    else:

        rca_report = (
            "ROOT CAUSE ANALYSIS UNAVAILABLE\n\n"
            f"Error: {result['error']}\n\n"
            f"Successful RCA tools: {successful_tools}\n"
            f"Failed RCA tools: {failed_tools}\n\n"
            "The RCA could not be completed. "
            "Manual investigation is required."
        )

    print("\nRCA report generated.")

    previous_response = state.get("final_response", "")

    return {
        "rca_report": rca_report,
        "final_response": (
            previous_response
            + "\n\n========== ROOT CAUSE ANALYSIS REPORT ==========\n"
            + rca_report
        )
    }



# ==========================================
# NODE: Dynamic Priority Reassessment
# ==========================================

def reassess_priority_node(state: AgentState):

    print("\n========== DYNAMIC PRIORITY REASSESSMENT ==========")

    # ----------------------------------
    # Get initial priority
    # ----------------------------------

    initial_priority = state.get("priority", "P4")

    priority_levels = ["P4", "P3", "P2", "P1"]

    if initial_priority not in priority_levels:
        initial_priority = "P4"

    results = state.get("diagnostic_results", {})

    # Default: no priority escalation
    escalation_reasons = []

    # ----------------------------------
    # Validate diagnostic availability
    # ----------------------------------

    if not isinstance(results, dict):

        print("Invalid diagnostic results. Priority unchanged.")

        reassessment_summary = (
            "Priority unchanged because diagnostic results "
            "were invalid."
        )

        previous_response = state.get("final_response", "")

        priority_summary = (
            "\n\n========== PRIORITY REASSESSMENT ==========\n"
            f"Initial Priority: {initial_priority}\n"
            f"Updated Priority: {initial_priority}\n"
            f"Priority Score: {state.get('priority_score', 'N/A')}\n"
            f"Reason: {reassessment_summary}\n"
        )

        return {
            "initial_priority": initial_priority,
            "priority": initial_priority,
            "priority_reassessed": True,
            "priority_escalation_reason": reassessment_summary,
            "final_response": previous_response + priority_summary
        }

    status_response = results.get("server_status", {})
    resource_response = results.get("server_resources", {})
    log_response = results.get("server_logs", {})

    # ----------------------------------
    # Check server connectivity
    # ----------------------------------

    if validate_tool_response(status_response):

        status_result = status_response.get("result", {})

        if isinstance(status_result, dict):

            server_status = str(
                status_result.get("status", "")
            ).strip().upper()

            if server_status == "UNREACHABLE":

                escalation_reasons.append(
                    "Server is unreachable."
                )

    # ----------------------------------
    # Check resource utilization
    # ----------------------------------

    if validate_tool_response(resource_response):

        resources = resource_response.get("result", {})

        if isinstance(resources, dict):

            cpu = resources.get("cpu_usage")
            memory = resources.get("memory_usage")
            disk = resources.get("disk_usage")

            if (
                isinstance(cpu, (int, float))
                and not isinstance(cpu, bool)
                and math.isfinite(cpu)
                and 0 <= cpu <= 100
                and cpu >= 95
            ):

                escalation_reasons.append(
                    f"Critical CPU utilization detected: {cpu}%."
                )

            if (
                isinstance(memory, (int, float))
                and not isinstance(memory, bool)
                and math.isfinite(memory)
                and 0 <= memory <= 100
                and memory >= 95
            ):

                escalation_reasons.append(
                    f"Critical memory utilization detected: {memory}%."
                )

            if (
                isinstance(disk, (int, float))
                and not isinstance(disk, bool)
                and math.isfinite(disk)
                and 0 <= disk <= 100
                and disk >= 95
            ):

                escalation_reasons.append(
                    f"Critical disk utilization detected: {disk}%."
                )

    # ----------------------------------
    # Check diagnostic logs
    # ----------------------------------

    if validate_tool_response(log_response):

        logs = log_response.get("result", [])

        if isinstance(logs, list):

            severe_log_found = any(
                isinstance(log, dict)
                and str(log.get("level", "")).strip().lower()
                in ["error", "critical"]
                for log in logs
            )

            # High resource utilization combined with
            # severe logs is additional evidence.
            if severe_log_found and not escalation_reasons:

                resources = (
                    resource_response.get("result", {})
                    if validate_tool_response(resource_response)
                    else {}
                )

                if isinstance(resources, dict):

                    cpu = resources.get("cpu_usage")
                    memory = resources.get("memory_usage")
                    disk = resources.get("disk_usage")

                    high_resource = any(
                        isinstance(value, (int, float))
                        and not isinstance(value, bool)
                        and math.isfinite(value)
                        and 90 <= value <= 100
                        for value in [cpu, memory, disk]
                    )

                    if high_resource:

                        escalation_reasons.append(
                            "Severe error logs detected alongside "
                            "high resource utilization."
                        )

    # ----------------------------------
    # Calculate updated priority
    # ----------------------------------

    updated_priority = initial_priority

    if escalation_reasons:

        current_index = priority_levels.index(initial_priority)

        # Escalate by one level only.
        updated_index = min(
            current_index + 1,
            len(priority_levels) - 1
        )

        updated_priority = priority_levels[updated_index]

    # ----------------------------------
    # Generate reassessment reason
    # ----------------------------------

    if escalation_reasons:

        reason = " ".join(escalation_reasons)

        reassessment_summary = (
            f"Priority escalated from {initial_priority} "
            f"to {updated_priority}. Evidence: {reason}"
        )

    else:

        reassessment_summary = (
            f"Priority remains {initial_priority}. "
            "No critical diagnostic evidence was found "
            "to justify priority escalation."
        )

    # ----------------------------------
    # Display reassessment
    # ----------------------------------

    print("Initial Priority:", initial_priority)

    print("Updated Priority:", updated_priority)

    print("Reassessment Reason:", reassessment_summary)

    # ----------------------------------
    # Add reassessment to final report
    # ----------------------------------

    previous_response = state.get("final_response", "")

    priority_summary = (
        "\n\n========== PRIORITY REASSESSMENT ==========\n"
        f"Initial Priority: {initial_priority}\n"
        f"Updated Priority: {updated_priority}\n"
        f"Priority Score: {state.get('priority_score', 'N/A')}\n"
        f"Reason: {reassessment_summary}\n"
    )

    # ----------------------------------
    # Return updated graph state
    # ----------------------------------

    return {
        "initial_priority": initial_priority,
        "priority": updated_priority,
        "priority_reassessed": True,
        "priority_escalation_reason": reassessment_summary,
        "final_response": previous_response + priority_summary
    }


# ==================================
# NODE 6: Diagnostic Decision
# ==================================

def diagnostic_decision_node(state: AgentState):

    print("\n========== DIAGNOSTIC DECISION ==========")

    results = state.get("diagnostic_results", {})

    previous_response = state.get("final_response", "")

    def manual_investigation(message):

        print(message)

        return {
            "remediation_required": False,
            "connectivity_investigation_required": False,
            "proposed_action": message,
            "final_response": (
                previous_response
                + "\n\n========== DIAGNOSTIC DECISION ==========\n"
                + message
                + "\nNo automated remediation will be performed."
            )
        }

    # ----------------------------------
    # Validate diagnostic results
    # ----------------------------------

    if not isinstance(results, dict):

        return manual_investigation(
            "Diagnostic results are invalid. "
            "Manual investigation required."
        )

    required_tools = [
        "server_status",
        "server_resources",
        "server_logs"
    ]

    # Check whether every tool returned a valid response.
    for tool_name in required_tools:

        response = results.get(tool_name)

        if not validate_tool_response(response):

            error = (
                response.get("error", "Unknown error")
                if isinstance(response, dict)
                else "Invalid tool response"
            )

            return manual_investigation(
                f"Diagnostic tool '{tool_name}' failed or returned "
                f"invalid data. Error: {error}. "
                "Manual investigation required."
            )

    status = results["server_status"]["result"]

    resources = results["server_resources"]["result"]

    logs = results["server_logs"]["result"]

    if not isinstance(status, dict):

        return manual_investigation(
            "Server status response has an invalid structure."
        )

    if not isinstance(resources, dict):

        return manual_investigation(
            "Server resource response has an invalid structure."
        )

    if not isinstance(logs, list):

        return manual_investigation(
            "Server log response has an invalid structure."
        )

    # ----------------------------------
    # Check server connectivity
    # ----------------------------------

    server_status = status.get("status")

    # Normalize server status to uppercase
    if isinstance(server_status, str):
        server_status = server_status.strip().upper()

    if server_status == "UNREACHABLE":

        decision = (
            "Server is unreachable. Investigate server connectivity, "
            "network path, and server availability."
        )

        print(decision)

        return {
            "remediation_required": False,
            "connectivity_investigation_required": True,
            "proposed_action": decision,
            "final_response": (
                previous_response
                + "\n\n========== DIAGNOSTIC DECISION ==========\n"
                + decision
                + "\nResource metrics cannot be treated as verified "
                "while the server is unreachable."
            )
        }

    if server_status != "REACHABLE":

        return {
            "remediation_required": False,
            "connectivity_investigation_required": True,
            "proposed_action": (
                "Server connectivity status is unknown or invalid. "
                "Manual investigation required."
            ),
            "final_response": (
                previous_response
                + "\n\nDIAGNOSTIC DECISION: "
                "Server connectivity status is unknown or invalid."
            )
        }

    # ----------------------------------
    # Validate resource metrics
    # ----------------------------------

    cpu = resources.get("cpu_usage")
    memory = resources.get("memory_usage")
    disk = resources.get("disk_usage")

    metrics = {
        "CPU": cpu,
        "Memory": memory,
        "Disk": disk
    }

    for metric_name, value in metrics.items():

        if (
            not isinstance(value, (int, float))
            or isinstance(value, bool)
            or not math.isfinite(value)
            or not 0 <= value <= 100
        ):

            return manual_investigation(
                f"{metric_name} usage is missing or invalid. "
                "Cannot safely make a remediation decision. "
                "Manual investigation required."
            )

    # ----------------------------------
    # Validate log entries
    # ----------------------------------

    if not all(isinstance(log, dict) for log in logs):

        return manual_investigation(
            "One or more server log entries have an invalid structure."
        )

    # ----------------------------------
    # Detect resource issues
    # ----------------------------------

    proposed_action = None

    if disk >= 95:

        proposed_action = (
            "Investigate disk capacity and identify large files. "
            "Do not delete files without approval."
        )

    elif memory >= 90:

        proposed_action = (
            "Investigate memory-intensive processes "
            "and possible memory leaks."
        )

    elif cpu >= 90:

        proposed_action = (
            "Investigate high CPU-consuming processes "
            "and application activity."
        )

    # ----------------------------------
    # Healthy server
    # ----------------------------------

    if proposed_action is None:

        decision = (
            "Server is healthy based on the available "
            "simulated diagnostics. No remediation required."
        )

        print(decision)

        return {
            "remediation_required": False,
            "connectivity_investigation_required": False,
            "proposed_action": "No remediation required.",
            "final_response": (
                previous_response
                + "\n\n========== DIAGNOSTIC DECISION ==========\n"
                + decision
                + f"\nCPU Usage: {cpu}%"
                + f"\nMemory Usage: {memory}%"
                + f"\nDisk Usage: {disk}%"
            )
        }

    # ----------------------------------
    # Remediation decision
    # ----------------------------------

    print(f"CPU Usage: {cpu}%")
    print(f"Memory Usage: {memory}%")
    print(f"Disk Usage: {disk}%")

    print("Proposed Action:", proposed_action)

    decision_summary = (
        "\n\n========== DIAGNOSTIC DECISION ==========\n"
        "Resource issue detected.\n"
        f"CPU Usage: {cpu}%\n"
        f"Memory Usage: {memory}%\n"
        f"Disk Usage: {disk}%\n"
        f"Proposed Action: {proposed_action}\n"
        "Human approval required before simulated remediation."
    )

    return {
        "remediation_required": True,
        "connectivity_investigation_required": False,
        "proposed_action": proposed_action,
        "final_response": previous_response + decision_summary
    }


# ==================================
# NODE 7: Process Other Incidents
# ==================================

async def process_other_issue_node(state: AgentState):

    print("\n========== PROCESSING OTHER INCIDENT ==========")

    issue_type = state.get("issue_type", "general")

    prompt = f"""
    You are an IT incident management assistant.

    Incident ID: {state.get('incident_id', 'UNKNOWN')}

    Incident Type: {issue_type}

    Incident Description:
    {state.get('message', '')}

    Analyze this {issue_type} incident.

    Provide:

    1. Incident summary
    2. Possible causes
    3. Troubleshooting steps
    4. Recommended next actions

    Important rules:

    - Do not invent diagnostic results.
    - Do not assume access to actual infrastructure.
    - Clearly distinguish possible causes from confirmed findings.
    - Do not execute remediation actions.
    """

    result = await safe_llm_call(
        prompt,
        f"{issue_type.capitalize()} incident analysis"
    )

    if result["status"] == "success":

        final_response = result["content"]

    else:

        final_response = (
            f"{issue_type.capitalize()} incident analysis is unavailable.\n"
            f"LLM error: {result['error']}\n"
            "Please investigate the incident manually."
        )

    print(f"\n{issue_type.capitalize()} incident analysis completed.")

    return {
        "final_response": final_response
    }