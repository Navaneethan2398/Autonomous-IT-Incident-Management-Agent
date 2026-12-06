
import os
import asyncio
import selectors

from dotenv import load_dotenv
from langgraph.types import Command
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.graph import create_graph

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")



async def start_incident(graph, config, incident_id):

    print("\n========== NEW INCIDENT DETAILS ==========")

    server_name = input("Enter Server Name: ").strip()

    description = input(
        "Enter Incident Description: "
    ).strip()

    if not server_name or not description:
        print("Server name and description are required.")
        return

    # Available simulator scenarios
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

    choice = input("\nChoose scenario (1-5): ").strip()

    if choice not in scenarios:
        print("Invalid scenario selection.")
        return

    scenario = scenarios[choice]

    print("\nSelected Scenario:", scenario)

    # Initial LangGraph state
    input_data = {
    # Incident information
    "message": description,
    "incident_id": incident_id,
    "issue_type": "",
    "server_name": server_name,

    # Simulator input
    "scenario": scenario,

    # Diagnostic information
    "tool_result": "",
    "diagnostic_results": {},
    "messages": [],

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

    print("\nStarting incident workflow...")

    result = await graph.ainvoke(
        input_data,
        config=config
    )

    interrupts = result.get("__interrupt__", [])

    if interrupts:
        print("\n========== HUMAN APPROVAL REQUIRED ==========")
        print(interrupts[0].value)

        print("\nIncident paused successfully.")
        print("Checkpoint saved in PostgreSQL.")
        print("Restart the application and choose resume.")
        print("Use the same incident ID to recover this workflow.")

    else:
        print("\n========== FINAL RESULT ==========")
        print(result.get("final_response", "No final response"))



async def resume_incident(graph, config):

    print("\nChecking PostgreSQL for a pending approval...")

    snapshot = await graph.aget_state(config)

    pending_interrupt = (
        snapshot.tasks
        and any(task.interrupts for task in snapshot.tasks)
    )

    if not pending_interrupt:
        print("\nNo pending human approval found.")
        print("Check the incident ID or start a new incident.")
        return

    print("\nPending approval found!")
    print("Incident state recovered from PostgreSQL.")

    decision = input(
        "\nApprove remediation? (yes/no): "
    ).strip().lower()

    approved = decision in ["yes", "y"]

    result = await graph.ainvoke(
        Command(resume={"approved": approved}),
        config=config
    )

    print("\n========== FINAL RESULT ==========")
    print(result.get("final_response", "No final response"))


async def main():

    if not DATABASE_URL:
        raise ValueError("DATABASE_URL is missing in .env")

    async with AsyncPostgresSaver.from_conn_string(
        DATABASE_URL
    ) as checkpointer:

        await checkpointer.setup()

        print("\nPostgreSQL Checkpointer Connected!")

        graph = create_graph(checkpointer)

        print("\n======================================")
        print(" AUTONOMOUS IT INCIDENT MANAGEMENT AGENT")
        print("======================================")

        mode = input(
            "\nChoose mode (start/resume): "
        ).strip().lower()

        incident_id = input(
            "Enter Incident ID: "
        ).strip()

        if not incident_id:
            print("Incident ID cannot be empty.")
            return

        config = {
            "configurable": {
                "thread_id": incident_id
            }
        }

        if mode == "start":

            await start_incident(
                graph,
                config,
                incident_id
            )

        elif mode == "resume":

            await resume_incident(
                graph,
                config
            )

        else:
            print("Invalid mode. Enter start or resume.")


if __name__ == "__main__":

    asyncio.run(
        main(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
