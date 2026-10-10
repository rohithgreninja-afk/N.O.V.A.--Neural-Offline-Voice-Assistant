import re
import subprocess
from pathlib import Path
from config import CONFIG, ROOT

BAD = re.compile(r"[&|;<>`$^%()\n\r]")
ALLOW = [
    ("dir",), ("ls",), ("pwd",), ("whoami",), ("hostname",), ("ipconfig",), ("ping",), ("tasklist",),
    ("nvidia-smi",), ("python", "--version"), ("pip", "list"), ("pip", "--version"), ("node", "--version"),
    ("npm", "--version"), ("ollama", "list"), ("ollama", "ps"), ("docker", "--version"),
    ("git", "--version"),
]


def _run(args, cwd=None, timeout=15):
    try:
        p = subprocess.run(args, capture_output=True, text=True, timeout=timeout, cwd=cwd, creationflags=0x08000000)
    except FileNotFoundError:
        return None, "not installed"
    except subprocess.TimeoutExpired:
        return None, "timed out"
    return p, ""


def terminal(command: str = "") -> str:
    c = command.strip()
    if not c or BAD.search(c):
        return "I can only run simple single commands."
    toks = c.lower().split()
    if not any(tuple(toks[: len(a)]) == a for a in ALLOW):
        return "I only run safe read only commands like ipconfig, whoami, ping, tasklist or nvidia smi."
    if toks == ["nvidia-smi"]:
        c = "nvidia-smi --query-gpu=name,temperature.gpu,utilization.gpu,memory.used,memory.total --format=csv,noheader"
    p, err = _run(["powershell", "-NoProfile", "-Command", c], cwd=str(ROOT.parent), timeout=20)
    if p is None:
        return f"The command {err}."
    out = (p.stdout or p.stderr).strip()
    if toks == ["nvidia-smi"] and out.count(",") >= 4:
        n, t, u, mu, mt = [x.strip() for x in out.splitlines()[0].split(",")]
        return f"{n}: {t} degrees, {u} utilization, {mu} of {mt} memory used."
    if toks == ["ipconfig"]:
        ips = re.findall(r"IPv4 Address[ .]*: ([\d.]+)", out)
        return ("Your IP address is " + " and ".join(ips) + ".") if ips else "I couldn't find an IP address."
    lines = [l.strip() for l in out.splitlines() if l.strip()]
    return " ".join(lines[:6])[:400] or "Done, no output."


def git(action: str = "status", repo: str = "") -> str:
    a = (action or "status").lower()
    repo = repo or CONFIG.get("git", {}).get("repo") or str(ROOT)
    if not Path(repo).is_absolute():  # a project name like "kronos"
        found = [d for d in ROOT.parent.iterdir() if d.is_dir() and repo.lower() in d.name.lower()]
        exact = [d for d in found if d.name.lower() == repo.lower()]
        found = exact or found
        if len(found) != 1:
            return f"I couldn't match a single project called {repo}."
        repo = str(found[0])
    cmds = {
        "status": ["status", "--short", "--branch"], "log": ["log", "-5", "--pretty=format:%s"],
        "branch": ["branch", "--show-current"], "diff": ["diff", "--stat"],
    }
    if a not in cmds:
        return "I can check git status, log, branch and diff. I don't change anything yet."
    p, err = _run(["git", "-C", repo] + cmds[a])
    if p is None:
        return f"Git {err}."
    if p.returncode:
        return "That folder is not a git repository." if "not a git" in p.stderr else "Git returned an error."
    out = p.stdout.strip()
    lines = out.splitlines()
    if a == "status":
        branch = re.sub(r"^## |\.\.\..*", "", lines[0]).split(" ")[0] if lines else "unknown"
        n = len(lines) - 1
        return f"On branch {branch}. " + (f"{n} changed file{'s' if n != 1 else ''}." if n else "Working tree clean.")
    if a == "log":
        return "Last commits: " + "; ".join(lines) + "." if lines else "No commits yet."
    if a == "branch":
        return f"You are on branch {out}." if out else "No branch checked out."
    return lines[-1].strip() + "." if lines else "No uncommitted changes."


def docker(action: str = "ps", name: str = "") -> str:
    a = (action or "ps").lower()
    fmt = {"ps": ["ps", "--format", "{{.Names}}: {{.Status}}"], "images": ["images", "--format", "{{.Repository}}:{{.Tag}}"]}
    if a in fmt:
        p, err = _run(["docker"] + fmt[a])
        if p is None or p.returncode:
            return "Docker doesn't seem to be running."
        lines = [l for l in p.stdout.splitlines() if l.strip()][:8]
        if a == "ps":
            return "Running containers: " + "; ".join(lines) + "." if lines else "No containers are running."
        return "Images: " + ", ".join(lines) + "." if lines else "You have no images."
    if a in ("start", "stop", "restart", "logs"):
        p, err = _run(["docker", "ps", "-a", "--format", "{{.Names}}"])
        if p is None or p.returncode:
            return "Docker doesn't seem to be running."
        names = [n for n in p.stdout.split() if name and name.lower() in n.lower()]
        if len(names) != 1:
            return f"I couldn't match a single container for {name}." if name else "Which container?"
        args = ["logs", "--tail", "5", names[0]] if a == "logs" else [a, names[0]]
        p, err = _run(["docker"] + args, timeout=60)
        if p is None or p.returncode:
            return f"Docker could not {a} {names[0]}."
        if a == "logs":
            return " ".join((p.stdout + p.stderr).split())[:400] or "No logs."
        return f"{a.capitalize()}{'ed' if a != 'stop' else 'ped'} {names[0]}."
    return "I can list containers and images, start, stop, restart, or show logs."
