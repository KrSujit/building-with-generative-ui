"""Builds and starts Dinner Planner: the agent, the React client and the Flutter client.

    python quickstart.py both            # build both clients, start the server
    python quickstart.py react           # the React client only
    python quickstart.py flutter         # the Flutter client only
    python quickstart.py both --gemini   # answer with Gemini (needs GEMINI_API_KEY)

Works the same on Windows, macOS and Linux. It checks what is installed,
installs the Python server into a .venv folder, builds the clients and starts
the server on port 8080. Run it again at any time; finished steps are quick.
"""
import argparse
import os
import pathlib
import re
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent
VENV = ROOT / ".venv"
PY = VENV / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def step(text):
    print(f"→ {text}", flush=True)


def fail(text):
    sys.exit(f"✗ {text}")


def run(cmd, cwd=ROOT):
    exe = shutil.which(cmd[0]) or cmd[0]          # npm is npm.cmd on Windows
    result = subprocess.run([exe, *cmd[1:]], cwd=cwd)
    if result.returncode:
        fail(f"{' '.join(cmd)} failed (exit code {result.returncode}).")


def version(cmd, pattern=r"(\d+)\.(\d+)(?:\.(\d+))?"):
    exe = shutil.which(cmd[0])
    if not exe:
        return None
    out = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True).stdout
    m = re.search(pattern, out)
    return tuple(int(x or 0) for x in m.groups()) if m else None


def check(name, found, needed):
    shown = ".".join(map(str, needed))
    if found is None:
        fail(f"{name} {shown} or later is needed, and it is not installed.")
    if found < needed:
        fail(f"{name} {shown} or later is needed; you have {'.'.join(map(str, found))}.")
    print(f"  {name:<8}{'.'.join(map(str, found))}  ✓")


def main():
    parser = argparse.ArgumentParser(description="Build and start Dinner Planner.")
    parser.add_argument("clients", nargs="?", default="both", choices=["both", "react", "flutter"])
    parser.add_argument("--gemini", action="store_true", help="answer with Gemini")
    parser.add_argument("--port", default="8080")
    args = parser.parse_args()
    react = args.clients in ("both", "react")
    flutter = args.clients in ("both", "flutter")

    step("Checking what is installed")
    check("Python", sys.version_info[:3], (3, 11, 0))
    if react:
        check("Node.js", version(["node", "--version"]), (22, 12, 0))
    if flutter:
        check("Flutter", version(["flutter", "--version"], r"Flutter (\d+)\.(\d+)\.(\d+)"), (3, 50, 0))

    step("Installing the Python server into .venv")
    if not PY.exists():
        run([sys.executable, "-m", "venv", str(VENV)])
    run([str(PY), "-m", "pip", "install", "--quiet", "-r", "requirements.txt"])
    run([str(PY), "scripts/build_catalog.py"])
    run([str(PY), "scripts/build_skills.py"])

    if react:
        step("Building the React client")
        run(["npm", "install", "--no-audit", "--no-fund", "--loglevel=error"], cwd=ROOT / "web")
        run(["npm", "run", "build", "--silent"], cwd=ROOT / "web")
    if flutter:
        step("Building the Flutter client (about a minute)")
        run(["flutter", "pub", "get"], cwd=ROOT / "flutter")
        run(["flutter", "build", "web", "--base-href", "/flutter/", "--no-web-resources-cdn"],
            cwd=ROOT / "flutter")

    if args.gemini and not os.environ.get("GEMINI_API_KEY"):
        fail("--gemini needs the GEMINI_API_KEY environment variable (Chapter 6).")
    step("Starting the server")
    server = [str(PY), "server/app.py", "--port", args.port] + (["--gemini"] if args.gemini else [])
    try:
        subprocess.run(server, cwd=ROOT)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
