"""Sandbox terminal: Docker container. Sirf projects/sandbox folder andar jata hai."""
import shutil
import uuid

import system


def argv(folder, command, network, name):
    return ["docker", "run", "--rm", "--name", name, "--memory", "1g", "--cpus", "2", "--pids-limit", "256",
            "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            "--network", "bridge" if network else "none",
            "-v", f"{folder}:/work", "-w", "/work", "python:3.12-slim", "sh", "-c", command]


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
