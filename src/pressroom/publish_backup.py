"""Independent macOS fallback for missed Publish triggers. Uses only Python and gh."""

import json
import os
import plistlib
import shutil
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

REPOSITORY = "dineshkrishna9999/meghasandesam"
WORKFLOW = "publish.yml"
BRANCH = "main"
GH = "/opt/homebrew/bin/gh"
INDIA = ZoneInfo("Asia/Kolkata")
LABEL = "com.meghasandesam.publish"
HOME = Path.home()
PLIST = HOME / "Library/LaunchAgents" / f"{LABEL}.plist"
SCRIPT = HOME / "Library/Application Support/Meghasandesam/publish_backup.py"
LOG = HOME / "Library/Logs/Meghasandesam.log"
DOMAIN = f"gui/{os.getuid()}"
SERVICE = f"{DOMAIN}/{LABEL}"


def needs_publish(runs: list[dict[str, str]], now: datetime) -> bool:
    if any(run["status"] != "completed" for run in runs):
        return False
    local = now.astimezone(INDIA)
    press = local.replace(hour=6, minute=0, second=0, microsecond=0)
    if local < press:
        press -= timedelta(days=1)
    if local < press + timedelta(minutes=10):
        return False
    for run in runs:
        started = datetime.fromisoformat(run["createdAt"])
        if started < press:
            continue
        cooldown = 55 if run["conclusion"] == "success" else 15
        if now - started < timedelta(minutes=cooldown):
            return False
    return True


def publish(action: str) -> None:
    now = datetime.now(UTC)
    stamp = now.astimezone(INDIA).isoformat(timespec="seconds")
    if action == "hourly-ac":
        power = subprocess.check_output(["/usr/bin/pmset", "-g", "batt"], text=True)
        if "AC Power" not in power.splitlines()[0]:
            print(f"{stamp} On battery; skipped before contacting GitHub.")
            return
    query = [
        GH,
        "run",
        "list",
        "--repo",
        REPOSITORY,
        "--workflow",
        WORKFLOW,
        "--branch",
        BRANCH,
        "--limit",
        "10",
        "--json",
        "createdAt,status,conclusion,event,url",
    ]
    runs = json.loads(subprocess.check_output(query, text=True, timeout=45))
    if not runs:
        raise SystemExit(f"{stamp} No Publish history available; not dispatching.")
    if action == "status":
        last = runs[0]
        print(
            "Latest GitHub run:",
            last["createdAt"],
            last["event"],
            last["conclusion"] or last["status"],
        )
        print(last["url"])
        return
    if any(run["status"] != "completed" for run in runs):
        print(f"{stamp} Publish already running or queued.")
        return
    if action != "now" and not needs_publish(runs, now):
        print(f"{stamp} Recent or active Publish run; skipped.")
        return
    if action == "check":
        print(f"{stamp} Publish overdue; dry run only.")
        return
    print(f"{stamp} Requesting Publish on GitHub...", flush=True)
    subprocess.run(
        [GH, "workflow", "run", WORKFLOW, "--repo", REPOSITORY, "--ref", BRANCH],
        check=True,
        timeout=45,
    )
    print("Request sent. Use Status to check the deployment.")


def loaded() -> bool:
    return subprocess.run(["/bin/launchctl", "print", SERVICE], capture_output=True).returncode == 0


def stop() -> None:
    if loaded():
        subprocess.run(["/bin/launchctl", "bootout", SERVICE], check=True)


def start(action: str) -> None:
    config = {
        "Label": LABEL,
        "ProgramArguments": ["/opt/homebrew/bin/python3", "-I", str(SCRIPT), action, "--tick"],
        "StartCalendarInterval": {"Minute": 10},
        "StandardOutPath": str(LOG),
        "StandardErrorPath": str(LOG),
    }
    PLIST.parent.mkdir(parents=True, exist_ok=True)
    previous = PLIST.read_bytes() if PLIST.exists() else None
    active = loaded()
    stop()
    try:
        PLIST.write_bytes(plistlib.dumps(config))
        subprocess.run(["/bin/launchctl", "bootstrap", DOMAIN, str(PLIST)], check=True)
    except (OSError, subprocess.CalledProcessError):
        if previous:
            PLIST.write_bytes(previous)
            if active:
                subprocess.run(["/bin/launchctl", "bootstrap", DOMAIN, str(PLIST)], check=True)
        else:
            PLIST.unlink(missing_ok=True)
        raise
    print(
        "Hourly at minute 10, while logged in.",
        "Charger only." if action == "hourly-ac" else "Includes battery.",
    )


def install() -> None:
    folder = HOME / "Desktop/Meghasandesam"
    folder.mkdir(exist_ok=True)
    SCRIPT.parent.mkdir(parents=True, exist_ok=True)
    if Path(__file__).resolve() != SCRIPT:
        shutil.copyfile(__file__, SCRIPT)
    for name, action in {
        "Publish Now": "now",
        "Status": "status",
        "Start Hourly (Charger Only)": "hourly-ac",
        "Start Hourly (Include Battery)": "hourly",
        "Stop Mac Timer": "stop",
    }.items():
        command = folder / f"{name}.command"
        command.write_text(
            "#!/bin/sh\nexec /opt/homebrew/bin/python3 -I "
            f'"$HOME/Library/Application Support/Meghasandesam/publish_backup.py" {action}\n'
        )
        command.chmod(0o700)
    print(f"Controls installed in {folder}. Timer unchanged.")


def main() -> None:
    action = sys.argv[1] if len(sys.argv) > 1 else "check"
    if action == "install":
        install()
    elif action == "stop":
        stop()
        PLIST.unlink(missing_ok=True)
        print("Mac timer stopped, including after login. GitHub's schedule is unchanged.")
    elif action in {"hourly-ac", "hourly"} and sys.argv[2:] != ["--tick"]:
        start(action)
    elif action in {"status", "check", "now", "--dispatch", "hourly-ac", "hourly"}:
        if action == "status":
            print("Mac timer:", "enabled" if loaded() else "off")
            if PLIST.exists():
                mode = plistlib.loads(PLIST.read_bytes())["ProgramArguments"][3]
                print(
                    {
                        "hourly-ac": "Hourly on charger",
                        "hourly": "Hourly including battery",
                        "--dispatch": "Original twice-daily backup",
                    }.get(mode, mode)
                )
            if LOG.exists():
                print("Last checks:", *LOG.read_text().splitlines()[-3:], sep="\n")
        publish(action)
    else:
        raise SystemExit("Unknown command")


if __name__ == "__main__":
    main()
