import asyncio
from app.core.llm import get_llm

async def main():
    llm = get_llm()

    response = await llm.ainvoke(
        "Reply with exactly: FitMind AI connected!"
    )

    print(response.content)

if __name__ == "__main__":
    asyncio.run(main())