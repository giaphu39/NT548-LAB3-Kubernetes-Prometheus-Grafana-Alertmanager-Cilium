"""Offline structural checks; requires PyYAML. Does not deploy a cluster."""
from pathlib import Path
import json
import ast
import yaml

ROOT = Path(__file__).resolve().parents[1]
def load(path):
    return list(yaml.safe_load_all((ROOT / path).read_text(encoding="utf-8-sig")))
def check(condition, description):
    if not condition:
        raise AssertionError(description)
    print("PASS:", description)

yamls = sorted(ROOT.rglob("*.yaml"))
for path in yamls:
    if path.name.endswith(".local.yaml"):
        continue
    docs = list(yaml.safe_load_all(path.read_text(encoding="utf-8-sig")))
    check(all(isinstance(doc, dict) for doc in docs), str(path.relative_to(ROOT)))
for path in (ROOT / "app").rglob("*.py"):
    ast.parse(path.read_text(encoding="utf-8-sig"))
values = load("monitoring/values.yaml")[0]
check(values["grafana"]["fullnameOverride"] == "lab3-grafana", "Grafana service name")
check(values["prometheus"]["prometheusSpec"]["serviceMonitorSelector"]["matchLabels"]["release"] == "lab3", "Prometheus selector")
check(values["alertmanager"]["alertmanagerSpec"]["alertmanagerConfigSelector"]["matchLabels"]["release"] == "lab3", "AlertmanagerConfig selector")
k8s = load("k8s/app/workloads.yaml")
services = {x["metadata"]["name"]:x for x in k8s if x["kind"] == "Service"}
deployments = {x["metadata"]["name"]:x for x in k8s if x["kind"] == "Deployment"}
check(set(services) == set(deployments) == {"gateway","catalog","orders"}, "three services and deployments")
for name, svc in services.items():
    pod_labels = deployments[name]["spec"]["template"]["metadata"]["labels"]
    check(svc["spec"]["selector"].items() <= pod_labels.items(), f"{name} service selector")
sm = load("monitoring/metrics/servicemonitor.yaml")[0]
check(sm["metadata"]["labels"]["release"] == "lab3", "ServiceMonitor release")
check(sm["spec"]["selector"]["matchLabels"].items() <= services["gateway"]["metadata"]["labels"].items(), "ServiceMonitor gateway label")
check(sm["spec"]["endpoints"][0]["port"] == services["gateway"]["spec"]["ports"][0]["name"], "named metrics port")
ing = load("monitoring/tls/ingresses.yaml")
check(len(ing) == 3 and len({x["spec"]["rules"][0]["host"] for x in ing}) == 3, "three HTTPS hostnames")
check(all(x["spec"]["ingressClassName"] == "cilium" and x["spec"]["tls"] for x in ing), "Cilium and TLS")
rules = load("monitoring/alerts/rules.yaml")[0]["spec"]["groups"][0]["rules"]
check(len(rules) == len({r["alert"] for r in rules}) == 3, "unique alert rules")
check(all(r["expr"] and r["for"] and r["labels"]["severity"] and r["annotations"]["summary"] and r["annotations"]["description"] for r in rules), "required rule fields")
ac = load("monitoring/alerts/notification.example.yaml")[0]
receiver = ac["spec"]["receivers"][0]
check(receiver["slackConfigs"][0]["apiURL"]["name"] == receiver["emailConfigs"][0]["authPassword"]["name"] == "lab3-notify", "Secret references for both integrations")
for file in ("cluster.json", "application.json"):
    d = json.loads((ROOT / "monitoring/dashboards" / file).read_text(encoding="utf-8-sig"))
    check(len(d["panels"]) >= 4 and all(p["datasource"]["uid"] == "prometheus" for p in d["panels"]), f"{file} panels and datasource")
    if file == "cluster.json":
        check(d["templating"]["list"][0]["name"] == "namespace" and all("$namespace" in p["targets"][0]["expr"] for p in d["panels"]), "namespace variable")
print("Offline structure checks passed; not a live Kubernetes/Helm validation.")

