
import asyncio

from app.utils.retry import invoke_with_retry


class MockTool:

    def __init__(self, failures_before_success=0, slow=False):
        self.failures_before_success = failures_before_success
        self.slow = slow
        self.calls = 0

    async def ainvoke(self, tool_input):

        self.calls += 1

        if self.slow:
            await asyncio.sleep(5)

        if self.calls <= self.failures_before_success:
            raise Exception("Simulated connection failure")

        return {
            "message": "Tool executed successfully",
            "input": tool_input
        }


async def main():

    # TEST 1: Fail twice, then succeed
    print("\n========== TEST 1 ==========")

    tool1 = MockTool(failures_before_success=2)

    result1 = await invoke_with_retry(
        tool=tool1,
        tool_input={"server_name": "SERVER01"},
        tool_name="Mock Server Tool",
        max_retries=3,
        delay=1,
        timeout=3
    )

    print("Final Result:", result1)

    # TEST 2: Fail all attempts
    print("\n========== TEST 2 ==========")

    tool2 = MockTool(failures_before_success=5)

    result2 = await invoke_with_retry(
        tool=tool2,
        tool_input={"server_name": "SERVER02"},
        tool_name="Mock Failed Tool",
        max_retries=3,
        delay=1,
        timeout=3
    )

    print("Final Result:", result2)

    # TEST 3: Tool timeout
    print("\n========== TEST 3 ==========")

    tool3 = MockTool(slow=True)

    result3 = await invoke_with_retry(
        tool=tool3,
        tool_input={"server_name": "SERVER03"},
        tool_name="Mock Slow Tool",
        max_retries=3,
        delay=1,
        timeout=1
    )

    print("Final Result:", result3)


if __name__ == "__main__":
    asyncio.run(main())
