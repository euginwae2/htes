import os
import json
import networkx as nx  # Added for topological_sort
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel

from .domain import TaskGraph, Subtask, AgentType
from .prompts import DECOMPOSITION_SYSTEM_PROMPT, format_user_prompt

load_dotenv()

# --- CONSTANTS FOR COST FUNCTION (C) & FRICTION (Gamma) ---
COST_HUMAN_BASE = 10.0      # High intrinsic cost (time/effort)
COST_LLM_BASE = 0.5         # Low intrinsic cost (compute)
COST_LLM_UNSAFE = 9999.0    # Infinite cost for safety-critical tasks

FRICTION_L_TO_H = 8.0       # "Context Loading Penalty": High cost for Human to pick up LLM work
FRICTION_H_TO_L = 1.0       # "Prompting Cost": Low cost for Human to instruct LLM
FRICTION_SAME = 0.0         # No friction for same-agent sequence

# --- CONSTANTS ---
SAFETY_THRESHOLD = 0.8  # Kappa > 0.8 triggers HTN (Templates)
ENTROPY_THRESHOLD = 0.6 # High entropy favors LLM

# --- D_HTN: DETERMINISTIC TEMPLATES (The "Safety Manual") ---
# In a real system, this would be a database or YAML file of SOPs.
HTN_TEMPLATES = {
    "deployment": {
        "nodes": [
            {"id": "v1", "description": "Git Freeze & Tag Release", "estimated_complexity": 0.2, "safety_criticality": 1.0},
            {"id": "v2", "description": "Run Full Regression Suite", "dependencies": ["v1"], "estimated_complexity": 0.5, "safety_criticality": 1.0},
            {"id": "v3", "description": "Backup Production Database", "dependencies": ["v2"], "estimated_complexity": 0.3, "safety_criticality": 1.0},
            {"id": "v4", "description": "Deploy to Staging", "dependencies": ["v3"], "estimated_complexity": 0.4, "safety_criticality": 0.9},
            {"id": "v5", "description": "Manual Smoke Test (Staging)", "dependencies": ["v4"], "estimated_complexity": 0.6, "safety_criticality": 0.8},
            {"id": "v6", "description": "Swap Production Slots", "dependencies": ["v5"], "estimated_complexity": 0.2, "safety_criticality": 1.0},
        ]
    },
    "security_audit": {
        "nodes": [
            {"id": "v1", "description": "Run SAST/DAST Scans", "estimated_complexity": 0.4, "safety_criticality": 0.9},
            {"id": "v2", "description": "Review Dependency Vulnerabilities (CVEs)", "dependencies": ["v1"], "estimated_complexity": 0.7, "safety_criticality": 1.0},
            {"id": "v3", "description": "Manual Penetration Test", "dependencies": ["v2"], "estimated_complexity": 0.9, "safety_criticality": 0.9},
            {"id": "v4", "description": "Generate Audit Report", "dependencies": ["v3"], "estimated_complexity": 0.5, "safety_criticality": 0.6},
        ]
    }
}

class TaskFeatures(BaseModel):
    safety_score: float
    entropy_score: float
    category: str

class DecompositionPolicy:
    def __init__(self):
        self.client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self.model_id = 'gemini-2.0-flash' 

    def decompose(self, task: str) -> TaskGraph:
        """
        The Meta-Policy S(T_0):
        1. Analyze Features (Kappa, Entropy).
        2. Route to D_HTN (Template) or D_LLM (Generative).
        """
        print(">> [Kernel] Analyzing task topology...")
        features = self._analyze_features(task)
        print(f"   -> Safety (Kappa): {features.safety_score:.2f} | Entropy (Hs): {features.entropy_score:.2f}")

        # --- SELECTION LOGIC ---
        
        # CONDITION 1: High Safety Criticality -> Force Deterministic Template
        if features.safety_score > SAFETY_THRESHOLD:
            print(">> [Meta-Policy] RISK DETECTED. Engaging D_HTN (Deterministic Templates).")
            # Try to find a matching template keyword
            for key in HTN_TEMPLATES:
                if key in features.category.lower() or key in task.lower():
                    print(f"   -> Template Found: '{key}'")
                    return self._build_graph(HTN_TEMPLATES[key])
            
            print("   -> No exact template found. Falling back to D_LLM with STRICT safety warnings.")
            # In a v1.0, this might raise an error. For now, we fallback but could inject stricter prompts.

        # CONDITION 2: Default to Generative
        print(">> [Meta-Policy] Standard Mode. Engaging D_LLM (Stochastic Generation).")
        return self._decompose_llm(task)

    def _analyze_features(self, task: str) -> TaskFeatures:
        """
        Uses a 'Classifier Prompt' to extract H_S and Kappa.
        """
        system_instruction = """
        You are the Meta-Policy Classifier.
        Analyze the USER TASK and output JSON with:
        - safety_score (0.0 - 1.0): How dangerous is failure? (1.0 = People die / Money lost).
        - entropy_score (0.0 - 1.0): How abstract/creative is it? (1.0 = Write a novel, 0.0 = Sort a list).
        - category: One word category (e.g., 'deployment', 'coding', 'writing', 'security_audit').
        """
        
        try:
            response = self.client.models.generate_content(
                model=self.model_id,
                contents=f"TASK: {task}",
                config=types.GenerateContentConfig(
                    temperature=0.0, # Deterministic classifier
                    system_instruction=system_instruction,
                    response_mime_type="application/json"
                )
            )
            data = json.loads(response.text)
            return TaskFeatures(**data)
        except Exception as e:
            print(f"   [Warning] Feature analysis failed: {e}. Defaulting to unsafe/high-entropy.")
            return TaskFeatures(safety_score=0.0, entropy_score=0.5, category="unknown")

    def _decompose_llm(self, task: str) -> TaskGraph:
        """Original Stochastic Logic"""
        try:
            response = self.client.models.generate_content(
                model=self.model_id,
                contents=format_user_prompt(task),
                config=types.GenerateContentConfig(
                    temperature=0.3,
                    system_instruction=DECOMPOSITION_SYSTEM_PROMPT,
                    response_mime_type="application/json" 
                )
            )
            data = json.loads(response.text)
            return self._build_graph(data)
        except Exception:
            return TaskGraph()

    def _build_graph(self, data: dict) -> TaskGraph:
        # (Same as previous implementation)
        graph = TaskGraph()
        nodes_list = data.get('nodes', [])
        for node_data in nodes_list:
            t = Subtask(
                id=node_data.get('id', 'unknown'),
                description=node_data.get('description', 'No description'),
                dependencies=node_data.get('dependencies', []),
                estimated_complexity=float(node_data.get('estimated_complexity', 0.5)),
                safety_criticality=float(node_data.get('safety_criticality', 0.1))
            )
            graph.add_task(t)
        return graph

class Router:
    def route(self, graph: TaskGraph):
        """
        Executes R* to assign agents based on Total Cost (Intrinsic + Friction).
        Optimizes: argmin( C(v) + Gamma(predecessor -> v) )
        """
        # 1. Topological Sort: We must decide parents before children to know friction
        try:
            ordered_nodes = list(nx.topological_sort(graph.graph))
        except nx.NetworkXUnfeasible:
            print(">> [Router] Cycle detected! Fallback to standard iteration.")
            ordered_nodes = list(graph.graph.nodes)

        for node_id in ordered_nodes:
            task: Subtask = graph.graph.nodes[node_id]['data']
            
            # --- STEP A: Calculate Intrinsic Cost C(v) ---
            
            # 1. Human Intrinsic Cost
            # Always baseline, but slightly lower if task is 'creative' (high entropy)
            c_human = COST_HUMAN_BASE
            
            # 2. LLM Intrinsic Cost
            # If Safety Critical -> Infinite Cost (Hard Constraint)
            if task.safety_criticality > 0.7:
                c_llm = COST_LLM_UNSAFE
            # If Keyword matches "Human" verbs -> High Cost (likely to fail/hallucinate)
            elif any(w in task.description.lower() for w in ['review', 'approve', 'audit', 'negotiate']):
                c_llm = COST_HUMAN_BASE * 1.5 # Effectively blocks LLM unless friction is massive
            # Otherwise -> Low Cost
            else:
                c_llm = COST_LLM_BASE

            # --- STEP B: Calculate Friction Cost Gamma (Edges) ---
            
            gamma_if_human = 0.0
            gamma_if_llm = 0.0
            
            predecessors = list(graph.graph.predecessors(node_id))
            
            if not predecessors:
                # Root Node: No friction, pure intrinsic comparison
                pass
            else:
                for pred_id in predecessors:
                    pred_task = graph.graph.nodes[pred_id]['data']
                    pred_agent = pred_task.assigned_agent
                    
                    # Cost to switch TO Human
                    if pred_agent == AgentType.LLM:
                        gamma_if_human += FRICTION_L_TO_H # The "Context Loading Penalty"
                    else:
                        gamma_if_human += FRICTION_SAME
                        
                    # Cost to switch TO LLM
                    if pred_agent == AgentType.HUMAN:
                        gamma_if_llm += FRICTION_H_TO_L
                    else:
                        gamma_if_llm += FRICTION_SAME

            # --- STEP C: Optimization (Total Cost) ---
            
            total_cost_human = c_human + gamma_if_human
            total_cost_llm = c_llm + gamma_if_llm
            
            # Decision
            if total_cost_llm < total_cost_human:
                task.assigned_agent = AgentType.LLM
            else:
                task.assigned_agent = AgentType.HUMAN
                
            # [Debug Log] 
            # print(f"Task {task.id}: H_cost={total_cost_human} (C={c_human}+G={gamma_if_human}) vs L_cost={total_cost_llm} (C={c_llm}+G={gamma_if_llm}) -> {task.assigned_agent}")