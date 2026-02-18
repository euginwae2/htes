import networkx as nx
from enum import Enum
from typing import List, Optional, Any
from pydantic import BaseModel, Field

# --- I. Agent Space (A) ---
class AgentType(str, Enum):
    HUMAN = "A_H"
    LLM = "A_L"

# --- II. Task Space (T) ---
class TaskStatus(str, Enum):
    PENDING = "PENDING"
    READY = "READY"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETE = "COMPLETE"
    FAILED = "FAILED"

class Subtask(BaseModel):
    id: str
    description: str
    dependencies: List[str] = Field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
    assigned_agent: Optional[AgentType] = None
    output_artifact: Optional[str] = None
    
    # Metrics for Cost Function (C)
    estimated_complexity: float = 0.5  # 0.0 (Trivial) to 1.0 (High Entropy)
    safety_criticality: float = 0.0    # 0.0 (Safe) to 1.0 (High Risk)

# --- III. The Task Graph (G) ---
class TaskGraph:
    def __init__(self):
        self.graph = nx.DiGraph()

    def add_task(self, task: Subtask):
        self.graph.add_node(task.id, data=task)
        for dep_id in task.dependencies:
            self.graph.add_edge(dep_id, task.id)

    def get_task(self, task_id: str) -> Subtask:
        return self.graph.nodes[task_id]['data']

    def get_ready_tasks(self) -> List[Subtask]:
        """Returns V_ready(t): Tasks where all predecessors are COMPLETE"""
        ready = []
        for node_id in self.graph.nodes:
            task = self.graph.nodes[node_id]['data']
            if task.status != TaskStatus.PENDING:
                continue
            
            preds = list(self.graph.predecessors(node_id))
            if all(self.graph.nodes[p]['data'].status == TaskStatus.COMPLETE for p in preds):
                ready.append(task)
        return ready

    def export_mermaid(self, orientation: str = "TD") -> str:
        """Visualizer for the R&D Notebook"""
        lines = [f"graph {orientation}"]
        lines.append("    classDef agentLLM fill:#e1f5fe,stroke:#01579b,stroke-width:2px;")
        lines.append("    classDef agentHuman fill:#fff3e0,stroke:#e65100,stroke-width:2px;")
        lines.append("    classDef statusDone fill:#e8f5e9,stroke:#2e7d32,stroke-dasharray: 5 5;")
        
        for node_id in self.graph.nodes:
            task = self.graph.nodes[node_id]['data']
            safe_desc = task.description.replace('"', "'")
            
            # Node Definition
            line = f'    {task.id}["{task.id}: {safe_desc}"]'
            lines.append(line)
            
            # Styling
            if task.status == TaskStatus.COMPLETE:
                lines.append(f"    class {task.id} statusDone;")
            elif task.assigned_agent == AgentType.LLM:
                lines.append(f"    class {task.id} agentLLM;")
            elif task.assigned_agent == AgentType.HUMAN:
                lines.append(f"    class {task.id} agentHuman;")

        for u, v in self.graph.edges:
            lines.append(f"    {u} --> {v}")

        return "\n".join(lines)