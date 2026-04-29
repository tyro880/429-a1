import asyncio
import json
import sys
from typing import Set
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

from models import SimulationState, TaskStatus, AgentStatus
from scheduler import Scheduler, generate_default_tasks, generate_default_agents


app = FastAPI(title="多Agent任务调度仿真平台")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class ConnectionManager:
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"WebSocket connected. Total connections: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)
        logger.info(f"WebSocket disconnected. Total connections: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        disconnected = set()
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.warning(f"Failed to send to websocket: {e}")
                disconnected.add(connection)
        
        for conn in disconnected:
            self.active_connections.discard(conn)
        
        if len(self.active_connections) > 0:
            logger.debug(f"Broadcasted to {len(self.active_connections)} connections")


manager = ConnectionManager()
scheduler = None
simulation_task = None
time_slice_counter = 0


class StartRequest(BaseModel):
    pass


class ResetRequest(BaseModel):
    pass


def create_scheduler():
    global scheduler
    agents = generate_default_agents()
    tasks = generate_default_tasks()
    scheduler = Scheduler(agents=agents, tasks=tasks)
    logger.info(f"Scheduler created with {len(tasks)} tasks and {len(agents)} agents")
    return scheduler


def get_current_state() -> dict:
    global scheduler, time_slice_counter
    if scheduler is None:
        create_scheduler()
    
    state = scheduler.get_state()
    return {
        "agents": [a.model_dump() for a in state.agents],
        "tasks": [t.model_dump() for t in state.tasks],
        "is_running": simulation_task is not None and not simulation_task.done(),
        "time_slice": time_slice_counter
    }


async def run_simulation():
    global scheduler, time_slice_counter, simulation_task
    
    logger.info("Starting simulation loop...")
    
    if scheduler is None:
        create_scheduler()
    
    try:
        while True:
            scheduled = scheduler.try_schedule()
            if scheduled:
                logger.info(f"Tasks scheduled at time slice {time_slice_counter}")
            
            scheduler.advance_time_slice()
            time_slice_counter += 1
            
            state = get_current_state()
            
            running_tasks = [t for t in scheduler.tasks if t.status == TaskStatus.RUNNING]
            completed_tasks = [t for t in scheduler.tasks if t.status == TaskStatus.COMPLETED]
            
            logger.info(f"Time slice {time_slice_counter}: "
                       f"Running={len(running_tasks)}, "
                       f"Completed={len(completed_tasks)}/10")
            
            await manager.broadcast(state)
            
            all_tasks_completed = all(
                t.status == TaskStatus.COMPLETED for t in scheduler.tasks
            )
            no_running_agents = all(
                a.status != AgentStatus.BUSY for a in scheduler.agents
            )
            
            if all_tasks_completed and no_running_agents:
                logger.info("All tasks completed! Simulation finished.")
                await manager.broadcast({
                    **state,
                    "simulation_completed": True
                })
                simulation_task = None
                break
            
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        logger.info("Simulation cancelled")
        simulation_task = None
        raise
    except Exception as e:
        logger.error(f"Simulation error: {e}", exc_info=True)
        simulation_task = None
        raise


@app.get("/api/state")
async def get_state_endpoint():
    return JSONResponse(content=get_current_state())


@app.post("/api/start")
async def start_simulation():
    global simulation_task, time_slice_counter
    
    logger.info("Start simulation requested")
    
    create_scheduler()
    time_slice_counter = 0
    
    if simulation_task is None or simulation_task.done():
        logger.info("Creating new simulation task")
        simulation_task = asyncio.create_task(run_simulation())
        simulation_task.add_done_callback(
            lambda t: logger.info(f"Simulation task done. Exception: {t.exception()}")
        )
    else:
        logger.info("Simulation already running")
    
    return JSONResponse(content={
        "status": "started",
        "message": "仿真已开始"
    })


@app.post("/api/reset")
async def reset_simulation():
    global simulation_task, scheduler, time_slice_counter
    
    logger.info("Reset simulation requested")
    
    if simulation_task and not simulation_task.done():
        simulation_task.cancel()
        try:
            await simulation_task
        except asyncio.CancelledError:
            pass
    
    simulation_task = None
    time_slice_counter = 0
    create_scheduler()
    
    state = get_current_state()
    await manager.broadcast(state)
    
    return JSONResponse(content={
        "status": "reset",
        "message": "仿真已重置"
    })


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        await websocket.send_json(get_current_state())
        
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
            except json.JSONDecodeError:
                pass
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)
