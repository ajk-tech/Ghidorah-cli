from __future__ import annotations
import sys
import json
import logging
import typer
from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Confirm, Prompt
from rich.spinner import Spinner
from rich.live import Live
from rich.markup import escape
from rich import print as rprint

app = typer.Typer(name="ghidorah", help="Ghidorah-CLI: Local AI Agent", add_completion=False, invoke_without_command=True)
console = Console()


@app.callback()
def default(ctx: typer.Context) -> None:
    if ctx.invoked_subcommand is None:
        console.print(Panel(
            "[bold green]Ghidorah-CLI[/] — Local AI Agent\n\n"
            "[bold cyan]ghidorah chat[/]          Interactive chat\n"
            "[bold cyan]ghidorah task[/] [dim]<goal>[/]   Plan & execute a task\n"
            "[bold cyan]ghidorah run[/]  [dim]<goal>[/]   Full ReAct agentic loop\n"
            "[bold cyan]ghidorah scan[/] [dim]<target>[/] Direct nmap scan (no model)\n"
            "[bold cyan]ghidorah tools[/]          List available tools\n"
            "[bold cyan]ghidorah memory[/]         View/clear long-term memory\n"
            "[bold cyan]ghidorah config[/]         Show current config",
            title="🐉 Ghidorah", border_style="green",
        ))


def _setup_logging() -> None:
    logging.basicConfig(
        level=logging.WARNING,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[logging.FileHandler("./logs/agent.log", encoding="utf-8")],
    )


def _approval_cb(tool: str, action: str, arguments: dict) -> bool:
    console.print(Panel(
        f"[bold yellow]Tool:[/] {tool}  [bold yellow]Action:[/] {action}\n"
        f"[bold yellow]Arguments:[/] {json.dumps(arguments, indent=2)}",
        title="[bold red]⚠ Approval Required",
        border_style="red",
    ))
    return Confirm.ask("[bold red]Allow this action?[/]", default=False)


def _get_agent():
    from agentcli.core.agent import Agent
    return Agent(approval_cb=_approval_cb)


@app.command()
def chat(
    resume: Optional[str] = typer.Option(None, "--resume", "-r", help="Resume session ID"),
    new: bool = typer.Option(False, "--new", "-n", help="Start a new session"),
) -> None:
    """Interactive chat with the agent."""
    _setup_logging()
    console.print(Panel(
        "[bold green]Ghidorah-CLI[/] — Local AI Agent\n"
        "Type [bold cyan]exit[/] or [bold cyan]quit[/] to leave. [bold cyan]/help[/] for commands.",
        title="🐉 Ghidorah", border_style="green",
    ))

    agent = _get_agent()

    if resume:
        if agent.resume_session(resume):
            console.print(f"[green]Resumed session: {resume}[/]")
        else:
            console.print(f"[red]Session {resume} not found. Starting new.[/]")
    elif new:
        agent.new_session()

    while True:
        try:
            user_input = Prompt.ask("\n[bold cyan]You[/]")
        except (EOFError, KeyboardInterrupt):
            console.print("\n[yellow]Goodbye![/]")
            break

        if not user_input.strip():
            continue
        if user_input.strip().lower() in ("exit", "quit"):
            console.print("[yellow]Goodbye![/]")
            break
        if user_input.strip() == "/help":
            _print_help()
            continue
        if user_input.strip() == "/sessions":
            _list_sessions(agent)
            continue
        if user_input.strip().startswith("/memory"):
            _show_memory(agent)
            continue

        console.print()
        response = ""
        with console.status("[bold green]Thinking...[/]", spinner="dots"):
            # Streaming token output
            buf: list[str] = []
            def on_token(t: str) -> None:
                buf.append(t)

            try:
                response = agent.chat(user_input, stream_cb=on_token)
            except Exception as e:
                console.print(f"[red]Error: {e}[/]")
                continue

        console.print(Panel(
            escape(response),
            title="[bold green]🐉 Ghidorah",
            border_style="green",
            expand=False,
        ))


@app.command()
def task(
    goal: str = typer.Argument(..., help="Goal to accomplish"),
    dry_run: bool = typer.Option(False, "--dry-run", help="Plan without executing"),
) -> None:
    """Plan and execute a specific task."""
    _setup_logging()
    agent = _get_agent()

    if dry_run:
        from agentcli.core.planner import Planner
        from agentcli.core.model import get_model
        planner = Planner(get_model().chat)
        queue = planner.create_plan(goal)
        table = Table(title=f"Plan: {goal}", show_lines=True)
        table.add_column("ID", style="cyan", width=4)
        table.add_column("Description", style="white")
        table.add_column("Status", style="yellow")
        for t in queue.all_tasks():
            table.add_row(str(t.id), t.description, t.status.value)
        console.print(table)
        return

    console.print(Panel(f"[bold]Goal:[/] {escape(goal)}", title="🎯 Task", border_style="blue"))
    with console.status("[bold green]Running agent...[/]", spinner="moon"):
        result = agent.run(goal)

    console.print(Panel(
        escape(result),
        title="[bold green]✅ Result",
        border_style="green",
    ))


@app.command()
def scan(
    target: str = typer.Argument(..., help="Target IP or hostname"),
    ports: str = typer.Option("", "--ports", "-p", help="Port range, e.g. 1-1000 (default: top 1000)"),
    full: bool = typer.Option(False, "--full", "-A", help="Full scan: all ports + service detection"),
    args: str = typer.Option("", "--args", help="Extra nmap arguments"),
) -> None:
    """Run an nmap scan directly (no model required)."""
    _setup_logging()
    from agentcli.tools.base import ToolCall
    from agentcli.tools.registry import get_registry

    extra: list[str] = []
    if full:
        extra += ["-p-", "-sV", "-T4", "--open"]
    elif ports:
        extra += ["-p", ports]
    if args:
        extra += args.split()

    call = ToolCall(tool="security", action="nmap", arguments={"target": target, "args": extra, "timeout": 600})

    console.print(Panel(f"[bold]nmap[/] {' '.join(extra)} {target}", title="🔍 Scan", border_style="blue"))

    approved = Confirm.ask("[bold red]Run nmap scan?[/]", default=False)
    if not approved:
        return

    registry = get_registry()
    with console.status("[bold green]Scanning...[/]", spinner="dots"):
        result = registry.execute(call)

    console.print(Panel(
        result.output if result.success else f"[red]{result.error}[/]",
        title="[bold green]✅ Scan Result" if result.success else "[bold red]❌ Scan Failed",
        border_style="green" if result.success else "red",
    ))


@app.command()
def run(goal: str = typer.Argument(..., help="Goal for full agentic run")) -> None:
    """Run a goal using the full ReAct agentic loop."""
    task(goal=goal, dry_run=False)



@app.command()
def config() -> None:
    """Show current configuration."""
    from agentcli.config import get_config
    cfg = get_config()
    console.print(Panel(json.dumps(cfg, indent=2), title="⚙ Config", border_style="cyan"))


@app.command()
def memory(
    clear: bool = typer.Option(False, "--clear", help="Clear long-term memory"),
    show: bool = typer.Option(True, "--show/--no-show"),
) -> None:
    """Manage agent memory."""
    from agentcli.memory.long_term import LongTermMemory
    from agentcli.config import get_config
    lt = LongTermMemory(get_config()["memory"].get("long_term_file", "./memory/long_term.json"))
    if clear:
        if Confirm.ask("[red]Clear all long-term memory?[/]", default=False):
            lt._data.clear()
            lt._save()
            console.print("[green]Memory cleared.[/]")
            return
    if show:
        console.print(Panel(json.dumps(lt.all(), indent=2), title="🧠 Long-Term Memory", border_style="magenta"))


@app.command()
def tools() -> None:
    """List available tools."""
    from agentcli.tools.registry import get_registry
    registry = get_registry()
    table = Table(title="Available Tools", show_lines=True)
    table.add_column("Tool", style="cyan")
    table.add_column("Actions", style="white")
    table.add_column("Approval", style="yellow")
    for name, tool in registry.all().items():
        table.add_row(
            name,
            ", ".join(tool.actions()),
            "✓ Required" if tool.requires_approval else "—",
        )
    console.print(table)


def _print_help() -> None:
    table = Table(title="Commands", show_lines=False, box=None)
    table.add_column("Command", style="cyan")
    table.add_column("Description", style="white")
    table.add_row("/help", "Show this help")
    table.add_row("/sessions", "List previous sessions")
    table.add_row("/memory", "Show memory context")
    table.add_row("exit / quit", "Exit the chat")
    console.print(table)


def _list_sessions(agent: Any) -> None:
    sessions = agent.list_sessions()
    if not sessions:
        console.print("[yellow]No saved sessions.[/]")
        return
    table = Table(title="Sessions", show_lines=True)
    table.add_column("ID", style="cyan")
    table.add_column("Created", style="white")
    table.add_column("Messages", style="yellow")
    for s in sessions:
        table.add_row(s["id"][:8] + "...", s.get("created_at", "")[:19], str(s.get("messages", 0)))
    console.print(table)


def _show_memory(agent: Any) -> None:
    msgs = agent._session.memory.to_list()
    for m in msgs[-5:]:
        role_color = {"user": "cyan", "assistant": "green", "system": "yellow"}.get(m["role"], "white")
        console.print(f"[{role_color}]{m['role'].upper()}:[/] {escape(m['content'][:200])}")


def main() -> None:
    app()
