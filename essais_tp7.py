"""Essais du TP7 sur un profil Minikube dédié. Exécuter depuis TP1."""
import json
import subprocess
import sys
import time
from pathlib import Path

PROFILE = "tp7-churn"
ROOT = Path(__file__).resolve().parent


def run(*args, check=True, timeout=300):
    print(">", *args, flush=True)
    return subprocess.run(args, cwd=ROOT, text=True, capture_output=True,
                          timeout=timeout, check=check)


def show(*args, **kwargs):
    result = run(*args, **kwargs)
    print(result.stdout, result.stderr, flush=True)
    return result


def kubectl(*args, **kwargs):
    return show("kubectl", "--context", PROFILE, "-n", "churn", *args, **kwargs)


def rollout():
    kubectl("rollout", "status", "deployment/churn-api", "--timeout=180s", timeout=200)


def main():
    if sys.argv[1:] == ["--cleanup"]:
        show("minikube", "stop", "-p", PROFILE)
        return
    profiles = run("minikube", "profile", "list", "-o", "json", check=False)
    try:
        data = json.loads(profiles.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("Impossible de lire les profils Minikube.")
    names = [p.get("Name") for key in ("valid", "invalid") for p in (data.get(key) or [])]
    if PROFILE in names:
        raise RuntimeError("Le profil tp7-churn existe déjà. Vérifiez son contenu avant de le réutiliser.")
    show("docker", "build", "-t", "churn-api:1.0", ".", timeout=1800)
    show("minikube", "start", "-p", PROFILE, "--driver=docker", "--cpus=2",
         "--memory=2200", timeout=1200)
    show("kubectl", "--context", PROFILE, "get", "nodes")
    show("minikube", "image", "load", "-p", PROFILE, "churn-api:1.0", timeout=900)
    kubectl("apply", "-f", "k8s/namespace.yaml")
    kubectl("apply", "-f", "k8s/demo/pod.yaml")
    kubectl("wait", "--for=condition=Ready", "pod/churn-pod", "--timeout=180s")
    kubectl("logs", "churn-pod")
    kubectl("delete", "-f", "k8s/demo/pod.yaml")
    kubectl("apply", "-f", "k8s/configmap.yaml")
    # Premier déploiement en version 1.0, sans modifier le fichier versionné.
    deployment = (ROOT / "k8s/deployment.yaml").read_text(encoding="utf-8-sig")
    deployment = deployment.replace("churn-api:2.0", "churn-api:1.0")
    print("> kubectl apply deployment 1.0", flush=True)
    subprocess.run(["kubectl", "--context", PROFILE, "-n", "churn", "apply", "-f", "-"],
                   input=deployment, text=True, cwd=ROOT, check=True)
    rollout()
    kubectl("apply", "-f", "k8s/service.yaml")
    kubectl("get", "deployment,replicaset,pods,service")
    kubectl("exec", "deploy/churn-api", "--", "printenv", "MODEL_URI")
    # Transfert temporaire vers le Service pour tester le client.
    import socket
    import urllib.request
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    forward = subprocess.Popen(
        ["kubectl", "--context", PROFILE, "-n", "churn", "port-forward",
         "service/churn-api", f"{port}:8000"],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(30):
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2):
                    break
            except OSError:
                if forward.poll() is not None:
                    raise RuntimeError("Le port-forward s'est arrêté.")
                time.sleep(1)
        else:
            raise RuntimeError("Le port-forward ne répond pas.")
        show(sys.executable, "client_k8s.py", f"http://127.0.0.1:{port}")
    finally:
        forward.terminate()
        forward.wait(timeout=10)
    print("Le port-forward vers un Service cible un seul Pod pour cette session.", flush=True)
    show("docker", "tag", "churn-api:1.0", "churn-api:2.0")
    show("minikube", "image", "load", "-p", PROFILE, "churn-api:2.0", timeout=900)
    kubectl("apply", "-f", "k8s/deployment.yaml")
    rollout()
    kubectl("rollout", "history", "deployment/churn-api")
    # Une image absente avec Never évite un téléchargement distant pendant l'essai.
    patch = [{"op": "replace", "path": "/spec/template/spec/containers/0/image",
              "value": "churn-api:9.9"},
             {"op": "replace", "path": "/spec/template/spec/containers/0/imagePullPolicy",
              "value": "Never"}]
    kubectl("patch", "deployment/churn-api", "--type=json", "-p", json.dumps(patch))
    kubectl("rollout", "status", "deployment/churn-api", "--timeout=30s", check=False)
    kubectl("get", "pods")
    kubectl("rollout", "undo", "deployment/churn-api")
    rollout()
    kubectl("scale", "deployment/churn-api", "--replicas=4")
    rollout()
    pods = kubectl("get", "pods", "-l", "app=churn-api", "-o", "json")
    name = json.loads(pods.stdout)["items"][0]["metadata"]["name"]
    kubectl("delete", "pod", name)
    rollout()
    kubectl("apply", "-f", "k8s/deployment.yaml")
    rollout()
    # Simulation d'une configuration invalide, puis restauration.
    kubectl("set", "env", "deployment/churn-api", "MODEL_URI=missing-model")
    kubectl("rollout", "status", "deployment/churn-api", "--timeout=30s", check=False)
    kubectl("get", "pods")
    kubectl("rollout", "undo", "deployment/churn-api")
    rollout()
    patch = [{"op": "replace", "path": "/spec/template/spec/containers/0/readinessProbe/httpGet/path",
              "value": "/sante"}]
    kubectl("patch", "deployment/churn-api", "--type=json", "-p", json.dumps(patch))
    kubectl("rollout", "status", "deployment/churn-api", "--timeout=30s", check=False)
    kubectl("get", "pods")
    kubectl("describe", "pods", "-l", "app=churn-api")
    kubectl("apply", "-f", "k8s/deployment.yaml")
    rollout()
    kubectl("get", "deployment,pods,service")
    print("Essais terminés. Pour arrêter ce profil : python essais_tp7.py --cleanup")


if __name__ == "__main__":
    try:
        main()
    except (subprocess.SubprocessError, RuntimeError, OSError) as exc:
        print("Échec :", exc, file=sys.stderr)
        if isinstance(exc, subprocess.CalledProcessError):
            print(exc.stdout, exc.stderr, file=sys.stderr)
        sys.exit(1)
