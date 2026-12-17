# Ping-pong

Responds to GET requests at `/pingpong` with "pong `count`" where `count` is the amount of requests that have been sent. The count is stored in a Postgres database running as a stateful set.

The AnalysisTemplate assumes Prometheus is installed and available at `prom-prometheus-server.monitoring.svc.cluster.local:80`.

## Run in k3d

Run these commands from `ping_pong/`.

These instructions assume no other Gateways are active.

```bash
k3d cluster create --agents 2 -p 8081:80@loadbalancer --port 8082:30080@agent:0 --k3s-arg '--disable=traefik@server:0'
kubectl apply --server-side -f https://github.com/envoyproxy/gateway/releases/latest/download/install.yaml
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=180s
kubectl apply -f ../k3d/gatewayclass.yaml
kubectl create namespace argo-rollouts
kubectl apply --server-side -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
kubectl create namespace exercises
kubectl apply -f manifests/
kubectl apply -f ../log_output/manifests/
```

View at http://localhost:8081/pingpong after a short time.

## Run in GKE

To run this version in GKE, change gatewayClassName in ../log_output/manifests/gateway.yaml to `gke-l7-global-external-managed`. The cluster needs the Gateway API enabled.

```bash
kubectl create namespace argo-rollouts
kubectl apply --server-side -n argo-rollouts -f https://github.com/argoproj/argo-rollouts/releases/latest/download/install.yaml
kubectl create namespace exercises
kubectl apply -f manifests/
kubectl apply -f ../log_output/manifests/
kubectl get gateway -n exercises
```

View at http://ADDRESS/pingpong after some time. (See ADDRESS with the last command)

## If you have an existing deployment

After applying the manifests, wait until the Rollout's pods are ready. Then remove the old Deployment if one exists as applying a Rollout does not replace a Deployment.

```bash
kubectl delete deployment ping-pong -n exercises --ignore-not-found
```
