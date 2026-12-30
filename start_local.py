"""Create a project-only environment, run the tests and open CampusCalc locally."""
from pathlib import Path
import os
import subprocess
import sys
import webbrowser

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)


def prepare():
    python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    print("[1/3] Preparing a private Python environment for this folder...", flush=True)
    if not python.is_file():
        subprocess.run([sys.executable, "-m", "venv", ".venv"], check=True)
    subprocess.run([str(python), "-m", "pip", "--disable-pip-version-check",
                    "install", "-q", "-r", "requirements.txt"], check=True)
    print("[2/3] Running the test suite...", flush=True)
    subprocess.run([str(python), "-m", "unittest", "-v"], check=True)
    return subprocess.call([str(python), __file__, "--serve"])


def run_app():
    from app import app
    from waitress import create_server
    for port in range(8000, 8010):
        try:
            server = create_server(app, host="127.0.0.1", port=port)
            break
        except OSError:
            continue
    else:
        print("Ports 8000 to 8009 are busy. Close other CampusCalc windows and retry.")
        return 1
    url = f"http://127.0.0.1:{port}/"
    print(f"\n[3/3] CampusCalc is ready at {url}", flush=True)
    print("Keep this window open. Press Ctrl+C here to stop.\n", flush=True)
    if os.name == "nt":
        try:
            webbrowser.open(url)
        except (OSError, webbrowser.Error):
            print("Open the address above in a browser.")
    server.run()
    return 0


if __name__ == "__main__":
    try:
        sys.exit(run_app() if sys.argv[1:] == ["--serve"] else prepare())
    except KeyboardInterrupt:
        print("CampusCalc stopped.")
    except subprocess.CalledProcessError as error:
        print("Setup did not finish. See the message above.")
        sys.exit(error.returncode)
