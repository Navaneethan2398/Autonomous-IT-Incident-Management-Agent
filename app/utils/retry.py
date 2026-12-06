
import asyncio


async def invoke_with_retry(
    tool,
    tool_input,
    tool_name,
    max_retries=3,
    delay=2,
    timeout=10
):
    """
    Executes an asynchronous tool with retry,
    timeout, and exponential backoff.

    Args:
        tool: LangChain tool to execute.
        tool_input: Input arguments for the tool.
        tool_name: Name of the tool.
        max_retries: Maximum number of attempts.
        delay: Initial retry delay in seconds.
        timeout: Maximum execution time per attempt.

    Returns:
        Dictionary containing execution status,
        result, attempts, and error details.
    """

    # Validate configuration
    if max_retries < 1:
        raise ValueError("max_retries must be at least 1")

    if delay < 0:
        raise ValueError("delay cannot be negative")

    if timeout <= 0:
        raise ValueError("timeout must be greater than 0")

    # Store the most recent error
    last_error = None

    # Retry loop
    for attempt in range(1, max_retries + 1):

        try:
            print(
                f"\n{tool_name}: Attempt {attempt}/{max_retries}"
            )

            # Execute tool with timeout
            result = await asyncio.wait_for(
                tool.ainvoke(tool_input),
                timeout=timeout
            )

            print(f"{tool_name}: Success!")

            return {
                "status": "success",
                "result": result,
                "attempts": attempt,
                "error": None
            }

        except asyncio.CancelledError:
            # Do not retry externally cancelled tasks
            raise

        except Exception as e:

            # Capture exception type and message
            error_message = str(e)

            last_error = (
                f"{type(e).__name__}: {error_message}"
                if error_message
                else type(e).__name__
            )

            print(
                f"{tool_name}: Attempt {attempt} failed: "
                f"{last_error}"
            )

            # Retry if attempts remain
            if attempt < max_retries:

                # Exponential backoff
                wait_time = delay * (2 ** (attempt - 1))

                print(
                    f"Retrying {tool_name} "
                    f"in {wait_time} seconds..."
                )

                await asyncio.sleep(wait_time)

    # All attempts failed
    print(
        f"\n{tool_name}: Failed after {max_retries} attempts."
    )

    return {
        "status": "failed",
        "result": None,
        "attempts": max_retries,
        "error": last_error
    }
