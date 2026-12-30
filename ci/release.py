"""Shared commands for Jenkins on Windows and GitHub Actions on Linux."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

REPO = "mismailde/campuscalc"
HOST_FILE = Path(".campus-host")


def required(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit("Missing setting: " + name)
    return value


def read(*command):
    return subprocess.check_output(command, text=True).strip()


def check_site(url, version, seconds=75):
    deadline = time.monotonic() + seconds
    last = "No reply"
    while True:
        try:
            with urllib.request.urlopen(url + "/health", timeout=8) as response:
                data = json.load(response)
            if isinstance(data, dict) and data.get("status") == "ok" and data.get("version") == version:
                with urllib.request.urlopen(url + "/", timeout=8) as page:
                    if page.status == 200 and b"CampusCalc" in page.read(256000):
                        print("Verified", url, "status ok, version", version)
                        return
                last = "Home page was not CampusCalc"
            else:
                last = "The expected version is not serving yet"
        except (OSError, ValueError, urllib.error.URLError) as exc:
            last = str(exc)
        if time.monotonic() >= deadline:
            raise SystemExit("Availability check failed: " + last)
        time.sleep(3)


def smoke(image, version):
    # Docker allocates a free loopback port, preserving the demo on 8081.
    container = read("docker", "run", "--rm", "-d", "-p", "127.0.0.1::8000", image)
    try:
        port = read("docker", "port", container, "8000/tcp").splitlines()[0].rsplit(":", 1)[1]
        check_site("http://127.0.0.1:" + str(int(port)), version)
    finally:
        subprocess.run(["docker", "logs", "--tail", "8", container], check=False)
        subprocess.run(["docker", "stop", "--time", "3", container], check=False)


def publish(image):
    user = required("HUB_USER")
    if user != REPO.split("/")[0]:
        raise SystemExit("Use the Docker Hub owner of " + REPO)
    token = required("HUB_TOKEN")
    env = dict(os.environ)
    env.pop("HUB_TOKEN", None)
    # Use a temporary Docker configuration to avoid changing Docker Desktop login.
    if not env.get("DOCKER_HOST"):
        env["DOCKER_HOST"] = read("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    env.pop("DOCKER_CONTEXT", None)
    with tempfile.TemporaryDirectory() as config:
        env["DOCKER_CONFIG"] = config
        subprocess.run(["docker", "login", "-u", user, "--password-stdin"],
                       input=token + "\n", text=True, env=env, check=True)
        subprocess.run(["docker", "push", image], env=env, check=True)


# Run this same script in Azure CLI on GitHub, or in a temporary CLI container on Windows.
AZURE = r"""
set -eu
export AZURE_CORE_ONLY_SHOW_ERRORS=true
if [ -n "${SP_SECRET:-}" ]; then
    az login --service-principal --username "$SP_CLIENT" --password="$SP_SECRET" --tenant "$SP_TENANT" --output none
    az account set --subscription "$SP_SUBSCRIPTION"
fi
app="$AZURE_WEBAPP_NAME"
group="$AZURE_RESOURCE_GROUP"
host=$(az webapp show -g "$group" -n "$app" --query defaultHostName -o tsv)
kind=$(az webapp config show -g "$group" -n "$app" --query linuxFxVersion -o tsv)
case "$kind" in
    DOCKER\|*|docker\|*) ;;
    *) echo "Use a classic single-container Linux App Service. Check hosting mode before deploying." >&2; exit 1 ;;
esac
az webapp config appsettings set -g "$group" -n "$app" --settings WEBSITES_PORT=8000 --output none
az webapp config container set -g "$group" -n "$app" --container-image-name "$CAMPUS_IMAGE" --container-registry-url https://index.docker.io --output none
az webapp restart -n "$app" -g "$group" --output none
printf '%s\n' "$host"
"""


def deploy(image, jenkins):
    HOST_FILE.unlink(missing_ok=True)
    env = dict(os.environ)
    env["CAMPUS_IMAGE"] = image
    if jenkins:
        settings = json.loads(Path(required("AZURE_FILE")).read_text(encoding="utf-8-sig"))
        mapping = {"SP_CLIENT": "clientId", "SP_SECRET": "clientSecret", "SP_TENANT": "tenantId",
                   "SP_SUBSCRIPTION": "subscriptionId", "AZURE_RESOURCE_GROUP": "resourceGroup",
                   "AZURE_WEBAPP_NAME": "webAppName"}
        for name, key in mapping.items():
            if not settings.get(key):
                raise SystemExit("Missing Jenkins Azure file field " + key)
            env[name] = settings[key]
        command = ["docker", "run", "--rm", "-i"]
        for variable in [*mapping, "CAMPUS_IMAGE"]:
            command += ["--env", variable]
        command += ["--entrypoint", "/bin/bash", "mcr.microsoft.com/azure-cli:azurelinux3.0", "-s"]
    else:
        required("AZURE_RESOURCE_GROUP")
        required("AZURE_WEBAPP_NAME")
        env.pop("SP_SECRET", None)
        command = ["bash", "-s"]
    output = subprocess.check_output(command, input=AZURE.encode("utf-8"), env=env)
    host = output.decode().strip().splitlines()[-1]
    if not re.fullmatch(r"[a-z0-9.-]+\.azurewebsites\.net", host, re.I):
        raise SystemExit("Azure did not return a usable public hostname")
    HOST_FILE.write_text(host, encoding="ascii")
    print("Deployment requested at https://" + host)


def main():
    version = required("APP_VERSION")
    if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,100}", version):
        raise SystemExit("Invalid version")
    image = REPO + ":" + version
    action = sys.argv[1]
    if action == "smoke":
        smoke(image, version)
    elif action == "publish":
        publish(image)
    elif action in ("azure-jenkins", "azure-actions"):
        deploy(image, action == "azure-jenkins")
    elif action == "verify":
        check_site("https://" + HOST_FILE.read_text(encoding="ascii").strip(), version, 480)
    else:
        raise SystemExit("Unknown action")


if __name__ == "__main__":
    main()
