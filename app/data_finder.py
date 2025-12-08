import asyncio
import random

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.broker import Broker
from app.models.db import AsyncSessionLocal
from app.models.task import Task

TODO_API_SIZE = 200
interval_seconds = 3600


async def periodic_task_runner(broker: Broker):
    while True:
        async with AsyncSessionLocal() as session:
            task = await find_data(session)
            await broker.publish_task(task.id)
        await asyncio.sleep(interval_seconds)


async def find_data(session: AsyncSession):
    todo_id = random.randint(1, TODO_API_SIZE)
    url = f"https://jsonplaceholder.typicode.com/todos/{todo_id}"
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url, timeout=5.0)
            data = response.json()
        except Exception:
            print(Exception)
            return

    new_task = Task(
        title=data.get("title"),
        description=f"from user: {data.get('userId')}",
        is_completed=data.get("completed")
    )

    session.add(new_task)
    await session.commit()

    return new_task
