
import os
import asyncio
import selectors

from dotenv import load_dotenv
from langgraph.types import Command
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.graph import create_graph

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


# ==========================================
# INPUT VALIDATION HELPERS
# ==========================================

def get_approval_decision():

    while True:

        decision = input(
            "\nApprove remediation? (yes/no): "
        ).strip().lower()

        if decision in ["yes", "y"]:
            return True

        elif decision in ["no", "n"]:
            return False

        else:
            print("Invalid input. Please enter yes or no.")


def get_menu_choice(prompt, valid_options):

    while True:

        choice = input(prompt).strip()

        if choice in valid_options:
            return choice

        print(
            f"Invalid selection. Choose from: "
            f"{', '.join(valid_options)}"
        )


# ==========================================
# DISPLAY PRIORITY INFORMATION
# ==========================================

def display_priority_information(state):

    print("\n========== INCIDENT PRIORITY RESULT ==========")

    print(
        "Initial Priority:",
        state.get("initial_priority", "Not assigned")
    )

    print(
        "Updated Priority:",
        state.get("priority", "Not assigned")
    )

    print(
        "Priority Score:",
        state.get("priority_score", "N/A")
    )

    print(
        "Priority Reason:",
        state.get("priority_reason", "Not available")
    )

    print(
        "Priority Reassessment:",
        state.get(
            "priority_escalation_reason",
            "Not available"
        )
    )


# ==========================================
# DISPLAY FINAL INCIDENT REPORT
# ==========================================

def display_final_result(result):

    print("\n========== FINAL INCIDENT REPORT ==========")

    print(
        result.get(
            "final_response",
            "No final response available."
        )
    )



# ==========================================
# START NEW INCIDENT
# ==========================================

async def start_incident(graph, config, incident_id):

    print("\n========== NEW INCIDENT DETAILS ==========")

    server_name = input(
        "Enter Server Name: "
    ).strip()

    description = input(
        "Enter Incident Description: "
    ).strip()

    if not server_name or not description:

        print("Server name and description are required.")
        return

    # ======================================
    # INCIDENT PRIORITIZATION INPUT
    # ======================================

    print("\n========== INCIDENT IMPACT DETAILS ==========")

    # Business Impact

    print("\nBusiness Impact:")
    print("1. Low")
    print("2. Moderate")
    print("3. High")
    print("4. Critical")

    impact_options = {
        "1": "low",
        "2": "moderate",
        "3": "high",
        "4": "critical"
    }

    impact_choice = get_menu_choice(
        "Choose business impact (1-4): ",
        impact_options
    )

    business_impact = impact_options[impact_choice]

    # Urgency

    print("\nUrgency:")
    print("1. Low")
    print("2. Moderate")
    print("3. High")
    print("4. Critical")

    urgency_choice = get_menu_choice(
        "Choose urgency (1-4): ",
        impact_options
    )

    urgency = impact_options[urgency_choice]

    # Number of affected servers

    while True:

        try:

            affected_servers = int(
                input(
                    "\nNumber of affected servers: "
                ).strip()
            )

            if affected_servers >= 1:
                break

            print("Enter a positive server count.")

        except ValueError:

            print("Enter a valid positive server count.")

    # Environment

    print("\nEnvironment:")
    print("1. Production")
    print("2. Development")
    print("3. Test")

    environment_options = {
        "1": "production",
        "2": "development",
        "3": "test"
    }

    environment_choice = get_menu_choice(
        "Choose environment (1-3): ",
        environment_options
    )

    environment = environment_options[environment_choice]

    # ======================================
    # SELECT DIAGNOSTIC SCENARIO
    # ======================================

    scenarios = {
        "1": "HEALTHY",
        "2": "HIGH_CPU",
        "3": "HIGH_MEMORY",
        "4": "DISK_FULL",
        "5": "UNREACHABLE"
    }

    print("\n========== SELECT DIAGNOSTIC SCENARIO ==========")

    print("1. HEALTHY")
    print("2. HIGH_CPU")
    print("3. HIGH_MEMORY")
    print("4. DISK_FULL")
    print("5. UNREACHABLE")

    scenario_choice = get_menu_choice(
        "\nChoose scenario (1-5): ",
        scenarios
    )

    scenario = scenarios[scenario_choice]

    print("\nSelected Scenario:", scenario)

    # ======================================
    # DISPLAY INCIDENT INFORMATION
    # ======================================

    print("\n========== INCIDENT INFORMATION ==========")

    print("Incident ID:", incident_id)
    print("Server Name:", server_name)
    print("Description:", description)

    print("\nBusiness Impact:", business_impact)
    print("Urgency:", urgency)
    print("Affected Servers:", affected_servers)
    print("Environment:", environment)

    # ======================================
    # INITIAL LANGGRAPH STATE
    # ======================================

    input_data = {

        # Incident information

        "message": description,
        "incident_id": incident_id,
        "issue_type": "",
        "server_name": server_name,

        # Incident prioritization

        "business_impact": business_impact,
        "urgency": urgency,
        "affected_servers": affected_servers,
        "environment": environment,

        # Priority assessment

        "priority": "",
        "priority_score": 0.0,
        "priority_reason": "",

        "initial_priority": "",
        "priority_reassessed": False,
        "priority_escalation_reason": "",

        # Simulator input

        "scenario": scenario,

        # Diagnostic information

        "tool_result": "",
        "diagnostic_results": {},
        "messages": [],

        # Root Cause Analysis

        "rca_results": {},
        "rca_report": "",

        # Diagnostic decisions

        "remediation_required": False,
        "connectivity_investigation_required": False,
        "proposed_action": "",

        # Human approval

        "approval_status": "",

        # Remediation

        "remediation_result": "",

        # Final response

        "final_response": ""
    }

    # ======================================
    # EXECUTE LANGGRAPH WORKFLOW
    # ======================================

    print("\nStarting incident workflow...")

    result = await graph.ainvoke(
        input_data,
        config=config
    )

    # ======================================
    # DISPLAY INCIDENT PRIORITY
    # ======================================

    display_priority_information(result)

    # ======================================
    # CHECK HUMAN APPROVAL INTERRUPT
    # ======================================

    interrupts = result.get("__interrupt__", [])

    if interrupts:

        print("\n========== HUMAN APPROVAL REQUIRED ==========")

        print(interrupts[0].value)

        print("\nIncident paused successfully.")
        print("Checkpoint saved in PostgreSQL.")

        print("\nRestart the application and choose resume.")
        print("Use the same incident ID to recover this workflow.")

    else:

        display_final_result(result)


# ==========================================
# RESUME EXISTING INCIDENT
# ==========================================

async def resume_incident(graph, config):

    print("\nChecking PostgreSQL for a pending approval...")

    snapshot = await graph.aget_state(config)

    # ======================================
    # CHECK PENDING INTERRUPT
    # ======================================

    pending_interrupt = (
        snapshot.tasks
        and any(
            task.interrupts
            for task in snapshot.tasks
        )
    )

    if not pending_interrupt:

        print("\nNo pending human approval found.")

        print("Check the incident ID or start a new incident.")

        return

    print("\nPending approval found!")

    print("Incident state recovered from PostgreSQL.")

    # ======================================
    # DISPLAY SAVED INCIDENT PRIORITY
    # ======================================

    saved_state = snapshot.values

    print("\n========== SAVED INCIDENT PRIORITY ==========")

    print(
        "Initial Priority:",
        saved_state.get("initial_priority", "Not assigned")
    )

    print(
        "Updated Priority:",
        saved_state.get("priority", "Not assigned")
    )

    print(
        "Priority Score:",
        saved_state.get("priority_score", "N/A")
    )

    print(
        "Priority Reason:",
        saved_state.get("priority_reason", "Not available")
    )

    print(
        "Priority Reassessment:",
        saved_state.get(
            "priority_escalation_reason",
            "Not available"
        )
    )

    # ======================================
    # HUMAN APPROVAL
    # ======================================

    approved = get_approval_decision()

    print(
        "\nApproval Decision:",
        "APPROVED" if approved else "REJECTED"
    )

    # ======================================
    # RESUME LANGGRAPH EXECUTION
    # ======================================

    print("\nResuming incident workflow...")

    result = await graph.ainvoke(
        Command(
            resume={
                "approved": approved
            }
        ),
        config=config
    )

    # ======================================
    # DISPLAY FINAL RESULT
    # ======================================

    display_final_result(result)


# ==========================================
# MAIN APPLICATION
# ==========================================

async def main():

    if not DATABASE_URL:

        raise ValueError(
            "DATABASE_URL is missing in .env"
        )

    # ======================================
    # CONNECT POSTGRESQL CHECKPOINTER
    # ======================================

    async with AsyncPostgresSaver.from_conn_string(
        DATABASE_URL
    ) as checkpointer:

        await checkpointer.setup()

        print("\nPostgreSQL Checkpointer Connected!")

        # ==================================
        # COMPILE LANGGRAPH
        # ==================================

        graph = create_graph(checkpointer)

        print("\n======================================")
        print(" AUTONOMOUS IT INCIDENT MANAGEMENT AGENT")
        print("======================================")

        # ==================================
        # SELECT APPLICATION MODE
        # ==================================

        mode = get_menu_choice(
            "\nChoose mode (start/resume): ",
            ["start", "resume"]
        ).lower()

        incident_id = input(
            "Enter Incident ID: "
        ).strip()

        if not incident_id:

            print("Incident ID cannot be empty.")
            return

        # ==================================
        # LANGGRAPH THREAD CONFIGURATION
        # ==================================

        config = {
            "configurable": {
                "thread_id": incident_id
            }
        }

        # ==================================
        # START NEW INCIDENT
        # ==================================

        if mode == "start":

            await start_incident(
                graph,
                config,
                incident_id
            )

        # ==================================
        # RESUME EXISTING INCIDENT
        # ==================================

        elif mode == "resume":

            await resume_incident(
                graph,
                config
            )


# ==========================================
# APPLICATION ENTRY POINT
# ==========================================

if __name__ == "__main__":

    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
