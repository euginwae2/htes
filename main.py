import sys
import time
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from sigma.kernel import DecompositionPolicy, Router
from sigma.domain import AgentType, TaskStatus

console = Console()

def main():
    console.print(Panel.fit("[bold cyan]System Sigma[/bold cyan] v0.1\nOrchestrator Initialized", border_style="cyan"))
    
    # 1. Initialize Kernel
    policy = DecompositionPolicy()
    router = Router()

    # 2. Ingest T_0
    t0 = Prompt.ask("[bold yellow]Enter High-Level Task (T_0)[/]")
    
    # 3. Decompose & Route
    with console.status("[bold green]Decomposing task topology..."):
        graph = policy.decompose(t0)
        router.route(graph)

    console.print(f"[dim]Graph generated with {len(graph.graph.nodes)} subtasks.[/dim]")
    
    # 4. Visualization Hook
    # console.print(graph.export_mermaid()) 

    # 5. Execution Loop
    while True:
        ready_tasks = graph.get_ready_tasks()
        
        # Check Termination Condition
        if not ready_tasks:
            pending_count = len([n for n in graph.graph.nodes if graph.graph.nodes[n]['data'].status == TaskStatus.PENDING])
            if pending_count == 0:
                console.print(Panel("[bold green]All tasks complete. System shutting down.[/]", border_style="green"))
                break
            else:
                console.print("[yellow]Waiting for dependencies to clear...[/]")
                time.sleep(2)
                continue

        for task in ready_tasks:
            console.rule(f"[bold]Executing {task.id}[/]")
            console.print(f"Task: [white]{task.description}[/]")
            
            if task.assigned_agent == AgentType.LLM:
                console.print(f"Agent: [bold blue]{AgentType.LLM.value}[/]")
                # Simulate LLM Work (In v0.2, this would act on files)
                with console.status("Generating content..."):
                    time.sleep(1.5) 
                task.status = TaskStatus.COMPLETE
                console.print("[green]✓ Output Generated[/green]")
            
            elif task.assigned_agent == AgentType.HUMAN:
                console.print(f"Agent: [bold orange1]{AgentType.HUMAN.value}[/]")
                console.print("[italic]Action required by Human Agent...[/]")
                Confirm.ask("Press Enter once you have completed this task")
                task.status = TaskStatus.COMPLETE
                console.print("[green]✓ Verified by Human[/green]")

if __name__ == "__main__":
    main()