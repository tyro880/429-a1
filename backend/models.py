from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


class AgentStatus(str, Enum):
    IDLE = "idle"
    BUSY = "busy"
    FAULT = "fault"


class TaskStatus(str, Enum):
    PENDING = "pending"
    READY = "ready"
    RUNNING = "running"
    COMPLETED = "completed"
    BLOCKED = "blocked"


class Agent(BaseModel):
    id: str
    name: str
    status: AgentStatus = AgentStatus.IDLE
    current_task_id: Optional[str] = None
    progress: float = 0.0


class Task(BaseModel):
    id: str
    name: str
    duration: int = Field(gt=0, description="任务需要的时间片数量")
    dependencies: List[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent_id: Optional[str] = None
    progress: float = 0.0
    required_slices: int = Field(default=0, description="已分配的时间片数量")


class SimulationState(BaseModel):
    agents: List[Agent]
    tasks: List[Task]
    is_running: bool = False
    time_slice: int = 0


class SimulationConfig(BaseModel):
    task_count: int = 10
    agent_count: int = 5
