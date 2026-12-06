
import os
import asyncio
import selectors

from dotenv import load_dotenv
from psycopg import AsyncConnection

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


async def test_connection():

    try:
        async with await AsyncConnection.connect(DATABASE_URL) as conn:

            async with conn.cursor() as cursor:

                await cursor.execute("SELECT current_database();")

                result = await cursor.fetchone()

                print("PostgreSQL connected successfully!")
                print("Database:", result[0])

    except Exception as e:
        print("Database connection failed:", e)


if __name__ == "__main__":

    asyncio.run(
        test_connection(),
        loop_factory=lambda: asyncio.SelectorEventLoop(
            selectors.SelectSelector()
        )
    )
