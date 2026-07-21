"""praxis mcp — serve the local brain over stdio MCP.

This is what `praxis connect` wires into Claude Code/Cursor/etc as
{"command": "praxis", "args": ["mcp"]} — launched on demand, no daemon.
stdout carries ONLY newline-delimited JSON-RPC responses; diagnostics go to
stderr.
"""
from __future__ import annotations

import json
import sys

import typer

app = typer.Typer(help="Serve the brain over stdio MCP.")


def _log(message: str) -> None:
    sys.stderr.write(f"[praxis-mcp] {message}\n")
    sys.stderr.flush()


@app.callback(invoke_without_command=True)
def mcp(ctx: typer.Context) -> None:
    """Run the stdio MCP server over the local brain artifact."""
    if ctx.invoked_subcommand is not None:
        return

    from praxis.brain.artifact import load_artifact
    from praxis.brain.mcp_server import BrainMCPServer
    from praxis.errors import BrainError
    from praxis.paths import get_brain_dir

    brain_dir = get_brain_dir()
    try:
        brain = load_artifact(brain_dir, verify=True)
    except BrainError as exc:
        _log(str(exc))
        raise typer.Exit(1)

    server = BrainMCPServer(brain)
    _log(f"Serving brain: {brain.manifest.knowledge_nodes} entities, {brain.manifest.claims} claims")

    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            request = json.loads(line)
        except json.JSONDecodeError as exc:
            _log(f"Bad JSON-RPC line: {exc}")
            continue

        try:
            response = server.handle_request(request)
        except Exception as exc:  # keep serving on any single-request failure
            _log(f"Unhandled error: {exc}")
            response = {
                "jsonrpc": "2.0",
                "error": {"code": -32603, "message": str(exc)},
                "id": request.get("id"),
            }

        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()
