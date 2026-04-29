import random
from typing import Dict, List, Optional
from collections import deque

from models import Agent, Task, AgentStatus, TaskStatus, SimulationState


class Scheduler:
    def __init__(self, agents: List[Agent], tasks: List[Task]):
        self.agents = agents
        self.tasks = tasks
        self._task_map: Dict[str, Task] = {t.id: t for t in tasks}
        self._agent_map: Dict[str, Agent] = {a.id: a for a in agents}
        self._build_dependency_graph()
        self._update_ready_tasks()

    def _build_dependency_graph(self):
        self._reverse_deps: Dict[str, List[str]] = {t.id: [] for t in self.tasks}
        for task in self.tasks:
            for dep_id in task.dependencies:
                if dep_id in self._reverse_deps:
                    self._reverse_deps[dep_id].append(task.id)

    def _update_ready_tasks(self):
        for task in self.tasks:
            if task.status == TaskStatus.PENDING:
                all_deps_completed = all(
                    self._task_map[dep_id].status == TaskStatus.COMPLETED
                    for dep_id in task.dependencies
                    if dep_id in self._task_map
                )
                if all_deps_completed and task.dependencies:
                    task.status = TaskStatus.READY
                elif not task.dependencies:
                    task.status = TaskStatus.READY

    def get_idle_agents(self) -> List[Agent]:
        return [a for a in self.agents if a.status == AgentStatus.IDLE]

    def get_ready_tasks(self) -> List[Task]:
        return [t for t in self.tasks if t.status == TaskStatus.READY]

    def assign_task(self, task: Task, agent: Agent):
        task.status = TaskStatus.RUNNING
        task.assigned_agent_id = agent.id
        task.progress = 0.0
        task.required_slices = 0

        agent.status = AgentStatus.BUSY
        agent.current_task_id = task.id
        agent.progress = 0.0

    def unblock_dependent_tasks(self, completed_task: Task):
        dependent_ids = self._reverse_deps.get(completed_task.id, [])
        for dep_id in dependent_ids:
            task = self._task_map.get(dep_id)
            if task and task.status == TaskStatus.PENDING:
                all_deps_completed = all(
                    self._task_map[dep].status == TaskStatus.COMPLETED
                    for dep in task.dependencies
                    if dep in self._task_map
                )
                if all_deps_completed:
                    task.status = TaskStatus.READY

    def advance_time_slice(self):
        for agent in self.agents:
            if agent.status == AgentStatus.BUSY and agent.current_task_id:
                task = self._task_map.get(agent.current_task_id)
                if task:
                    task.required_slices += 1
                    progress = task.required_slices / task.duration
                    task.progress = min(progress, 1.0)
                    agent.progress = task.progress

                    if task.progress >= 1.0:
                        task.status = TaskStatus.COMPLETED
                        agent.status = AgentStatus.IDLE
                        agent.current_task_id = None
                        agent.progress = 0.0
                        self.unblock_dependent_tasks(task)

    def try_schedule(self) -> bool:
        idle_agents = self.get_idle_agents()
        ready_tasks = self.get_ready_tasks()

        if not idle_agents or not ready_tasks:
            return False

        assigned = False
        for agent in idle_agents:
            if ready_tasks:
                task = ready_tasks.pop(0)
                self.assign_task(task, agent)
                assigned = True

        return assigned

    def get_state(self) -> SimulationState:
        return SimulationState(
            agents=self.agents.copy(),
            tasks=self.tasks.copy(),
            is_running=True
        )


def generate_default_tasks() -> List[Task]:
    tasks = [
        Task(id="t1", name="初始化系统", duration=3, dependencies=[]),
        Task(id="t2", name="加载配置", duration=2, dependencies=["t1"]),
        Task(id="t3", name="连接数据库", duration=4, dependencies=["t2"]),
        Task(id="t4", name="验证权限", duration=2, dependencies=["t2"]),
        Task(id="t5", name="加载数据缓存", duration=5, dependencies=["t3"]),
        Task(id="t6", name="启动API服务", duration=3, dependencies=["t4", "t5"]),
        Task(id="t7", name="启动任务队列", duration=2, dependencies=["t3"]),
        Task(id="t8", name="预热搜索引擎", duration=4, dependencies=["t5"]),
        Task(id="t9", name="发送启动通知", duration=2, dependencies=["t6", "t7"]),
        Task(id="t10", name="系统就绪检查", duration=3, dependencies=["t8", "t9"]),
    ]
    return tasks


def generate_default_agents() -> List[Agent]:
    names = ["Alpha", "Beta", "Gamma", "Delta", "Epsilon"]
    return [
        Agent(id=f"a{i+1}", name=names[i], status=AgentStatus.IDLE)
        for i in range(5)
    ]
