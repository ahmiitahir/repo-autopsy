"""Repo Autopsy MCP server (stdio). All tools are read-only.
Set REPO_AUTOPSY_ROOTS to limit readable folders. Set REPO_AUTOPSY_OFFLINE=1 to disable every network call."""
import contextlib
from typing import Any

from . import claims, complexity, cycles, deps, report, secrets_scan, security
from . import __version__
from .common import resolve_project

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

mcp = MCPServer("repo-autopsy", version=__version__, instructions="Read-only code checks for Python, TypeScript and JavaScript projects. Pass an absolute project folder path.")


@contextlib.contextmanager
def _errors():
    """Turn any failure into a ToolError so the agent sees the cause instead of a bare 'Error executing tool X'.
    The SDK adds the tool name in front of the message."""
    try:
        yield
    except ToolError:
        raise
    except (ValueError, PermissionError, OSError) as e:
        raise ToolError(str(e)) from e
    except Exception as e:  # a bug in a checker: still say what failed
        raise ToolError(f"internal error, {type(e).__name__}: {e}") from e


@mcp.tool()
def scan_complexity(path: str, limit: int = 10) -> dict:
    """Cyclomatic complexity per function: median, P90, share above the limit and the worst offenders. Python built in; JS/TS needs lizard."""
    with _errors():
        return complexity.scan(resolve_project(path), limit=limit)


@mcp.tool()
def scan_cycles(path: str) -> dict:
    """Import graph for Python and JS/TS: import cycles, files in cycles, fan-in/out and instability."""
    with _errors():
        return cycles.scan(resolve_project(path))


@mcp.tool()
def scan_security(path: str, use_external_tools: bool = True) -> dict:
    """Pattern checks for evidence-backed security rules (SQL built from strings, eval, shell=True, unsafe logging, path from request, TLS off and more), plus bandit and semgrep when installed. Semgrep runs only when REPO_AUTOPSY_SEMGREP_CONFIG names rules."""
    with _errors():
        return security.scan(resolve_project(path), use_external=use_external_tools)


@mcp.tool()
def scan_secrets(path: str, use_gitleaks: bool = True) -> dict:
    """Scan the working tree for secret-like strings (values masked) and an unignored or tracked .env; git history needs gitleaks."""
    with _errors():
        return secrets_scan.scan(resolve_project(path), use_gitleaks=use_gitleaks)


@mcp.tool()
def scan_dependencies(path: str, offline: bool | None = None) -> dict:
    """List pinned dependencies (requirements, pyproject, Pipfile, poetry, npm, yarn, pnpm) and look up known advisories in OSV (network). Offline when offline=true or REPO_AUTOPSY_OFFLINE is set."""
    with _errors():
        return deps.scan(resolve_project(path), offline=offline)


@mcp.tool()
def verify_architecture_claims(
    path: str,
    cited_paths: list[str] | str | None = None,
    components: list[dict[str, Any]] | None = None,
    dependencies: list[dict[str, Any]] | None = None,
    claims_json: str | dict | None = None,
) -> dict:
    """Check an architecture description against the code. Pass what the description says: cited_paths (files and folders it names),
    components ([{"name", "paths": []}]) and dependencies ([{"from", "to", "evidence_paths": []}]). claims_json (a JSON string or object
    with the same three keys) is also accepted, and is combined with the plain arguments. Returns missing paths, component coverage and
    dependency precision, recall and F1 against the import graph."""
    with _errors():
        root = resolve_project(path)
        return claims.verify(root, claims.build_claims(claims_json, cited_paths, components, dependencies))


@mcp.tool()
def quality_report(path: str, offline: bool | None = None, use_external_tools: bool = True) -> dict:
    """Run all checks and return statuses, a short fix-first list and key metrics. No composite score. Offline when offline=true or REPO_AUTOPSY_OFFLINE is set."""
    with _errors():
        return report.run(resolve_project(path), offline=offline, use_external=use_external_tools)


def main():
    mcp.run()


if __name__ == "__main__":
    main()
