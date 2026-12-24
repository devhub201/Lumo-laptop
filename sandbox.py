"""Sandbox terminal: Docker container, laptop pe ya tumhare VPS pe (SSH)."""
import re
import shlex
import shutil
import uuid

import system


def argv(folder, command, network, name):
    return ["docker", "run", "--rm", "--name", name, "--memory", "1g", "--cpus", "2", "--pids-limit", "256",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--network", "bridge" if network else "none",
            "-v", f"{folder}:/work", "-w", "/work", "python:3.12-slim", "sh", "-c", command]


def remote_line(command, network, name):
    """VPS pe chalne wali line. Folder wahan ka ~/lumo-sandbox hai."""
    line = shlex.join(argv("LUMO_DIR", command, network, name))
    return 'mkdir -p "$HOME/lumo-sandbox" && ' + line.replace("LUMO_DIR:/work", '"$HOME/lumo-sandbox:/work"', 1)


def run_remote(store, host, port, command, network, stop):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@-]*", host):
        raise ValueError("sandbox_ssh aisa ho: user@ip")
    if not (shutil.which("ssh") and shutil.which("scp")):
        raise ValueError("ssh/scp nahi mila. Windows pe OpenSSH Client on karo.")
    folder = store.projects / "sandbox"
    folder.mkdir(exist_ok=True)
    opts = ["-o", "BatchMode=yes", "-o", "ConnectTimeout=15"]  # password nahi, sirf SSH key
    ssh = ["ssh", "-p", str(int(port)), *opts, host]
    name = "lumo-" + uuid.uuid4().hex[:8]
    out = system.run_command([*ssh, "mkdir -p lumo-sandbox"], folder, stop, timeout=60)
    if out.startswith("exit code 0") and any(folder.iterdir()):
        out = system.run_command(["scp", "-r", "-P", str(int(port)), *opts, f"{folder}/.", f"{host}:lumo-sandbox/"],
                                 folder, stop, timeout=300)
    if not out.startswith("exit code 0"):
        return "VPS tak files nahi pahunchi.\n" + out
    out = system.run_command([*ssh, remote_line(command, network, name)], folder, stop, timeout=300)
    if not out.startswith("exit code"):
        system.run_command([*ssh, f"docker kill {name}"], folder, type(stop)(), timeout=30)
    return out


def run(store, command, network, stop):
    if not shutil.which("docker"):
        raise ValueError("Sandbox ke liye Docker install karo (Windows pe Docker Desktop).")
    folder = store.projects / "sandbox"
    folder.mkdir(exist_ok=True)
    name = "lumo-" + uuid.uuid4().hex[:8]
    out = system.run_command(argv(folder, command, network, name), folder, stop, timeout=300)
    if not out.startswith("exit code"):  # roka gaya: container bhi band karo
        system.run_command(["docker", "kill", name], folder, type(stop)(), timeout=30)
    return out
