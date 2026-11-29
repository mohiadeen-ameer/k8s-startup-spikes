"""ResoGlide controller — reserve startup-peak resources, then release them.

A single reconcile loop drives two controllers:

  * Inflator — for each gated workload Pod, creates a "resource placeholder"
               Pod that reserves the startup-peak delta, then binds the workload
               Pod to the placeholder's node (scheduler Binding API) and lifts
               the scheduling gate.

  * Deflator — once a workload Pod is Ready and a settle window has elapsed,
               deletes its placeholder Pod so the reserved capacity returns to
               the cluster for consolidation (e.g. Karpenter).

Workload contract (set by the workload author in the pod template):

  * label      resoglide.example.com/enabled: "true"
  * annotation resoglide.example.com/startup-resource: "memory=1024Mi,cpu=500m"
  * schedulerName: resoglide                (disables default scheduler)
  * spec.schedulingGates: [{name: resoglide.example.com/resource-ready}]
"""
import os
import time

from kubernetes import client, config

NAMESPACE = os.environ.get("RESOGLIDE_NAMESPACE", "default")
ENABLED_LABEL = "resoglide.example.com/enabled"
STARTUP_RESOURCE_ANNOTATION = "resoglide.example.com/startup-resource"
PLACEHOLDER_ANNOTATION = "resoglide.example.com/placeholder"
READY_AT_ANNOTATION = "resoglide.example.com/ready-at"
RELEASED_ANNOTATION = "resoglide.example.com/released"
GATE_NAME = "resoglide.example.com/resource-ready"
PLACEHOLDER_KIND_LABEL = "resoglide.example.com/kind"
SETTLE_SECONDS = int(os.environ.get("RESOGLIDE_SETTLE_SECONDS", "20"))
PLACEHOLDER_IMAGE = os.environ.get(
    "RESOGLIDE_PLACEHOLDER_IMAGE", "startup-peak-demo:latest"
)
RECONCILE_SECONDS = 2


def parse_resources(spec: str):
    out = {}
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        k, v = part.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)


class ResoGlide:
    def __init__(self):
        config.load_kube_config()
        self.api = client.CoreV1Api()

    # ---------------------------------------------------------------- helpers
    def has_gate(self, pod):
        return any(g.name == GATE_NAME for g in (pod.spec.scheduling_gates or []))

    def placeholder_name(self, pod):
        return f"{pod.metadata.name}-resoglide"

    def get_placeholder(self, pod):
        try:
            return self.api.read_namespaced_pod(
                self.placeholder_name(pod), pod.metadata.namespace)
        except client.ApiException as e:
            if e.status == 404:
                return None
            raise

    def annotate(self, pod, **kv):
        patch = {"metadata": {"annotations": dict(kv)}}
        self.api.patch_namespaced_pod(pod.metadata.name, pod.metadata.namespace, patch)

    def create_placeholder(self, pod):
        reqs = parse_resources(pod.metadata.annotations[STARTUP_RESOURCE_ANNOTATION])
        body = client.V1Pod(
            metadata=client.V1ObjectMeta(
                name=self.placeholder_name(pod),
                namespace=pod.metadata.namespace,
                labels={
                    PLACEHOLDER_KIND_LABEL: "resource-placeholder",
                    "resoglide.example.com/for": pod.metadata.name,
                },
                owner_references=[client.V1OwnerReference(
                    api_version="v1", kind="Pod", name=pod.metadata.name,
                    uid=pod.metadata.uid, controller=True, block_owner_deletion=True,
                )],
            ),
            spec=client.V1PodSpec(
                containers=[client.V1Container(
                    name="holder",
                    image=PLACEHOLDER_IMAGE,
                    image_pull_policy="IfNotPresent",
                    command=["python3", "-c", "import time; time.sleep(86400)"],
                    resources=client.V1ResourceRequirements(requests=reqs),
                )],
                restart_policy="Never",
            ),
        )
        created = self.api.create_namespaced_pod(pod.metadata.namespace, body)
        log(f"inflator: placeholder {pod.metadata.namespace}/{created.metadata.name} "
            f"requests={reqs}")

    def ensure_bound(self, pod, node):
        """Bind the pod to `node`; returns True when the pod carries a nodeName."""
        if pod.spec.node_name:
            return True
        binding = client.V1Binding(
            metadata=client.V1ObjectMeta(name=pod.metadata.name),
            target=client.V1ObjectReference(api_version="v1", kind="Node", name=node),
        )
        try:
            self.api.create_namespaced_pod_binding(
                pod.metadata.name, pod.metadata.namespace, binding)
        except Exception as e:  # noqa: BLE001
            # The Kubernetes python client can raise a client-side
            # ValidationError on the (empty) response body even though the
            # bind request succeeded server-side. Re-read to confirm.
            log(f"inflator: bind call raised {type(e).__name__} (verifying result)")
        fresh = self.api.read_namespaced_pod(pod.metadata.name, pod.metadata.namespace)
        return bool(fresh.spec.node_name)

    # ---------------------------------------------------------------- reconcile
    def reconcile_inflate(self, pod):
        if pod.metadata.annotations.get(PLACEHOLDER_ANNOTATION):
            return
        if pod.status.phase != "Pending":
            return
        placeholder = self.get_placeholder(pod)
        if placeholder is None:
            self.create_placeholder(pod)
            return
        if placeholder.status.phase != "Running" or not placeholder.spec.node_name:
            return
        # The reservation is in place: lift the gate, then bind 1:1.
        if self.has_gate(pod):
            self.api.patch_namespaced_pod(
                pod.metadata.name, pod.metadata.namespace,
                {"spec": {"schedulingGates": []}},
                _content_type="application/merge-patch+json")
        if self.ensure_bound(pod, placeholder.spec.node_name):
            self.annotate(pod, **{PLACEHOLDER_ANNOTATION: placeholder.metadata.name})
            log(f"inflator: bound {pod.metadata.namespace}/{pod.metadata.name} "
                f"-> node {placeholder.spec.node_name}")

    def reconcile_deflate(self, pod):
        name = pod.metadata.annotations.get(PLACEHOLDER_ANNOTATION)
        if not name:
            return
        if pod.metadata.annotations.get(RELEASED_ANNOTATION):
            return
        ready = all(c.ready for c in (pod.status.container_statuses or []))
        if not ready or pod.status.phase != "Running":
            return
        now = time.time()
        ready_at = pod.metadata.annotations.get(READY_AT_ANNOTATION)
        if ready_at is None:
            self.annotate(pod, **{READY_AT_ANNOTATION: str(now)})
            log(f"deflator: {pod.metadata.namespace}/{pod.metadata.name} Ready, "
                f"settling {SETTLE_SECONDS}s ...")
            return
        if now - float(ready_at) < SETTLE_SECONDS:
            return
        try:
            self.api.delete_namespaced_pod(name, pod.metadata.namespace)
            log(f"deflator: released placeholder {pod.metadata.namespace}/{name}")
        except client.ApiException as e:
            if e.status != 404:
                raise
        self.annotate(pod, **{RELEASED_ANNOTATION: "true"})

    def run(self):
        log("resoglide: reconcile loop running")
        while True:
            try:
                pods = self.api.list_namespaced_pod(
                    NAMESPACE, label_selector=f"{ENABLED_LABEL}=true").items
            except Exception as e:  # noqa: BLE001
                log(f"resoglide: list error {type(e).__name__}: {e}")
                time.sleep(RECONCILE_SECONDS)
                continue
            for pod in pods:
                for fn in (self.reconcile_inflate, self.reconcile_deflate):
                    try:
                        fn(pod)
                    except Exception as e:  # noqa: BLE001
                        log(f"resoglide: {fn.__name__} error on {pod.metadata.name}: "
                            f"{type(e).__name__}: {e}")
            time.sleep(RECONCILE_SECONDS)


if __name__ == "__main__":
    ResoGlide().run()
