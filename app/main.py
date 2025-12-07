import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from starlette import status
from starlette.responses import Response
from starlette.websockets import WebSocket, WebSocketDisconnect

from app.broker import Broker
from app.data_finder import find_data, periodic_task_runner
from app.models.db import get_async_session, init_db
from app.models.task import TaskDTO, TaskCreateDTO, Task, TaskUpdate
from app.web_socket_manager import ConnectionManager

tasks_broker = Broker("tasks.id")


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    asyncio.create_task(periodic_task_runner(tasks_broker))
    await tasks_broker.connect_nats()
    await tasks_broker.subscribe(send_notification)

    yield

    await tasks_broker.close_nats()


app = FastAPI(
    title="todo ",
    description="api for web api course",
    lifespan=lifespan
)

@app.get("/tasks")
async def get_all_tasks(session: AsyncSession = Depends(get_async_session)):
    result = await session.execute(select(Task))

    return result.scalars().all()


@app.post("/tasks", response_model=TaskDTO)
async def create_tasks(new_task: TaskCreateDTO, session: AsyncSession = Depends(get_async_session)):
    db_task = Task(**new_task.model_dump())

    session.add(db_task)
    await session.commit()
    await session.refresh(db_task)

    return db_task


@app.get("/tasks/{id}")
async def get_task_by_id(task_id: int, session: AsyncSession = Depends(get_async_session)):
    task = await session.get(Task, task_id)

    if task is None:
        raise HTTPException(status_code=404)

    return task


@app.patch("/tasks/{id}", response_model=TaskDTO)
async def update_task(
        task_id: int,
        task_in: TaskUpdate,
        session: AsyncSession = Depends(get_async_session)
):
    task = await session.get(Task, task_id)

    if task is None:
        raise HTTPException(status_code=404)

    update_data = task_in.model_dump(exclude_unset=True)

    for key, value in update_data.items():
        setattr(task, key, value)

    session.add(task)
    await session.commit()
    await session.refresh(task)

    return task


@app.delete("/tasks/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
        task_id: int,
        session: AsyncSession = Depends(get_async_session)
):
    task = await session.get(Task, task_id)

    if task is None:
        raise HTTPException(status_code=404, detail=f"Task with id {task_id} not found")

    await session.delete(task)
    await session.commit()

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/task-generator/run")
async def find_new_task(background_task: BackgroundTasks, session: AsyncSession = Depends(get_async_session)):
    background_task.add_task(find_data, session)
    return {"status": "running"}


ws_manager = ConnectionManager()


@app.websocket("/ws/tasks")
async def connect_websocket(websocket: WebSocket):
    await ws_manager.connect(websocket)

    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(data)

    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)


async def send_notification(msg):
    await ws_manager.broadcast(f"{msg.data.decode()}")
