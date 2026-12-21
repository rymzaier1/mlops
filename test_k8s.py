"""Vérifie les relations entre les manifestes du TP7 sans cluster."""
from pathlib import Path

import yaml

K8S = Path(__file__).parent / "k8s"


def manifest(name):
    return yaml.safe_load((K8S / name).read_text(encoding="utf-8-sig"))


def test_namespace_and_objects():
    namespace = manifest("namespace.yaml")["metadata"]["name"]
    assert namespace == "churn"
    for name in ("configmap.yaml", "deployment.yaml", "service.yaml", "demo/pod.yaml"):
        assert manifest(name)["metadata"]["namespace"] == namespace


def test_service_selects_deployment():
    deployment = manifest("deployment.yaml")["spec"]
    service = manifest("service.yaml")["spec"]
    labels = deployment["template"]["metadata"]["labels"]
    for selector in (deployment["selector"]["matchLabels"], service["selector"]):
        assert selector and all(labels.get(k) == v for k, v in selector.items())
    container = deployment["template"]["spec"]["containers"][0]
    assert service["ports"][0]["targetPort"] == container["ports"][0]["containerPort"]
    assert service["type"] == "NodePort"


def test_configuration_and_probes():
    config = manifest("configmap.yaml")
    container = manifest("deployment.yaml")["spec"]["template"]["spec"]["containers"][0]
    assert container["envFrom"][0]["configMapRef"]["name"] == config["metadata"]["name"]
    assert config["data"]["MODEL_URI"] == "model"
    for probe in ("readinessProbe", "livenessProbe"):
        assert container[probe]["httpGet"]["path"] == "/health"
        assert container[probe]["httpGet"]["port"] == container["ports"][0]["containerPort"]


def test_rollout_and_resources():
    deployment = manifest("deployment.yaml")["spec"]
    assert deployment["replicas"] == 2
    assert deployment["strategy"]["type"] == "RollingUpdate"
    assert deployment["strategy"]["rollingUpdate"]["maxUnavailable"] == 0
    resources = deployment["template"]["spec"]["containers"][0]["resources"]
    assert resources["requests"]["memory"] == "256Mi"
    assert resources["limits"]["memory"] == "1Gi"
