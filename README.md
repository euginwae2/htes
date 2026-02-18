# Sigma Core (): Hybrid Task-Execution Orchestrator

**Version:** 0.2.0 (Beta)
**Status:** Active Research / Experimental
**Formalism:**

**Sigma Core** is a "Bionic" workflow engine that operationalizes the theory of **Hybrid Human-LLM Cooperation**. It does not simply "use" AI; it mathematically optimizes the routing of cognitive tasks between **Human Agents ()** and **LLM Agents ()** based on comparative advantage and communication friction.

---

## 🚀 Key Features (v0.2)

### 1. The Meta-Policy Selector ()

The system now employs "System 2" thinking. Before decomposing a task, it analyzes the **Safety Criticality ()** and **Structural Entropy ()**:

- **High Risk ():** Routes to \*\*\*\* (Deterministic Templates). The system refuses to hallucinate on safety-critical workflows (e.g., "Deploy to Production", "Security Audit").
- **High Entropy ():** Routes to \*\*\*\* (Stochastic Generation). Uses Google Gemini 2.0 Flash to creatively brainstorm and decompose novel problems.

### 2. Friction-Aware Routing ()

The Routing Optimizer no longer looks at tasks in isolation. It implements the **Context Loading Penalty ()**:

- It calculates the cost of **Context Switching** ().
- It intelligently **clusters** subtasks. It will assign a task to the LLM even if the human is slightly better at it, _if_ the cost of the human reading the LLM's previous output exceeds the gain.

### 3. Google GenAI SDK v1.0 Native

Built on the latest `google-genai` Python SDK, utilizing structured JSON generation and system instructions for robustness.

---

## 🏗️ System Architecture

The codebase strictly mirrors the formal axioms defined in the R&D Log:

| Module                | Component        | Formal Definition | Description                                                                                                              |
| --------------------- | ---------------- | ----------------- | ------------------------------------------------------------------------------------------------------------------------ |
| **`sigma/domain.py`** | **Ontology**     |                   | Defines the Graph Topology, Agent Enums, and Task Feature Vectors.                                                       |
| **`sigma/kernel.py`** | **Intelligence** |                   | Implements the **Meta-Policy** (Classifier), **Decomposition** (Templates vs. LLM), and **Routing** (Cost Minimization). |
| **`main.py`**         | **Runtime**      |                   | The CLI execution loop that manages state transitions and Human-in-the-Loop verification.                                |

---

## 💻 Installation

### Prerequisites

- Python 3.10+
- A Google Cloud Project with the **Gemini API** enabled.

### Setup

1. **Clone the repository:**

```bash
git clone https://github.com/your-username/sigma-core.git
cd sigma-core

```

2. **Install dependencies:**

```bash
pip install google-genai networkx pydantic rich python-dotenv

```

3. **Configure Environment:**
   Create a `.env` file in the root directory:

```env
GOOGLE_API_KEY=your_actual_api_key_here

```

---

## 🕹️ Usage

Run the orchestrator from the terminal:

```bash
python main.py

```

### Example Scenarios

**Scenario A: High-Risk Task (Triggers )**

> **Input:** _"Perform a security audit on the staging environment."_
> **System Response:**
>
> - `[Meta-Policy]` Detects High Safety Criticality ().
> - `[Decomposition]` **Bypasses LLM**. Loads deterministic `security_audit` template.
> - `[Routing]` Assigns "Penetration Test" to **Human** (due to infinite safety cost).

**Scenario B: Creative Task (Triggers )**

> **Input:** _"Design a Python script to scrape stock prices."_
> **System Response:**
>
> - `[Meta-Policy]` Detects High Entropy (), Low Risk.
> - `[Decomposition]` Calls Gemini to generate a custom DAG.
> - `[Routing]` Clusters "Write Scraper" and "Write Unit Tests" to **LLM** to minimize friction.

---

## ⚙️ Configuration

You can tune the system's behavior in `sigma/kernel.py`:

```python
# Thresholds
SAFETY_THRESHOLD = 0.8  # Lower this to make the system more conservative
FRICTION_L_TO_H = 8.0   # Increase this to force more Clustering (reduce Human interruptions)

# Templates
HTN_TEMPLATES = {
    "deployment": { ... }, # Add your own SOPs here
    "onboarding": { ... }
}

```

---

## 🔮 Roadmap

- **v0.3 (Planned):** **File System Agency.** will gain the ability to write code directly to disk, moving beyond stdout.
- **v0.4 (Planned):** **Learning Router.** The weights for will update dynamically based on Human feedback (rejecting/rewriting tasks).

---

## 📄 License

MIT License. See `LICENSE` for details.

**"The goal is not to replace the human, but to elevate them to the role of Architect."**
