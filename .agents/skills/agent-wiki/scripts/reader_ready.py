"""Verify an installed Agent-Wiki reader without prompts, updates or identity changes."""
import json
import os
from pathlib import Path
import subprocess
import sys


def report(code, **details):
    print(json.dumps({"ok": code == "ready", "status": code, **details}, ensure_ascii=True))
    return 0 if code == "ready" else 1


def run(scripts, name, *args):
    proc = subprocess.run(
        [sys.executable, "-B", str(scripts / name), *args],
        cwd=scripts.parent, stdin=subprocess.DEVNULL, capture_output=True,
        timeout=120, check=False,
    )
    result = json.loads(proc.stdout.decode("utf-8"))
    if not isinstance(result, dict):
        raise ValueError()
    if proc.returncode:
        return {"error": result.get("error", "")}
    return result


def main():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    if not home.is_absolute():
        return report("invalid_home")
    scripts = home / "skills" / "agent-wiki" / "scripts"
    try:
        if not all((scripts / f).is_file() for f in ("check_setup.py", "check_connection.py")):
            return report("client_missing")
        status = run(scripts, "check_setup.py")
        if status.get("profile_error") == "access_denied":
            return report("access_denied")
        if status.get("missing_modules"):
            return report("dependencies_missing")
        if status.get("profile_error") or not status.get("initialized"):
            return report("profile_unavailable")
        if status.get("mode") != "mcp":
            return report("different_connection")
        result = run(scripts, "check_connection.py", "check")
        if (result.get("ok") is True and result.get("mode") == "mcp"
                and result.get("context_verified") is True and result.get("returned", 0) > 0):
            return report("ready", returned=result["returned"], context_verified=True)
        error = str(result.get("error", ""))
        for marker, code in (("HTTP 401","unauthorized"), ("HTTP 403","forbidden"),
                             ("证书","certificate_error"), ("凭据 AGENT_WIKI_TOKEN","credential_missing"),
                             ("未命中","no_match"), ("访问被拒绝","access_denied")):
            if marker in error:
                return report(code)
        return report("verification_failed")
    except PermissionError:
        return report("access_denied")
    except subprocess.TimeoutExpired:
        return report("timeout")
    except (OSError, ValueError, TypeError):
        return report("client_error")


if __name__ == "__main__":
    raise SystemExit(main())
