# Log output

Two containers within a single pod and share a volume. log-writer generates a random string on startup and writes a line with the random string and timestamp to a file every 5 seconds. log-reader reads the file and provides the content at `/`.

## Run in k3d

Run these commands from `log_output/`.

```bash
k3d cluster create --agents 2 -p 8081:80@loadbalancer --port 8082:30080@agent:0 --k3s-arg '--disable=traefik@server:0'
kubectl apply --server-side -f https://github.com/envoyproxy/gateway/releases/latest/download/install.yaml
kubectl -n envoy-gateway-system rollout status deployment/envoy-gateway --timeout=180s
kubectl apply -f ../k3d/gatewayclass.yaml
kubectl create namespace exercises
kubectl apply -f manifests/
kubectl apply -f ../ping_pong/manifests/
```

View at http://localhost:8081 after a short time. Increase the count by making requests to http://localhost:8081/pingpong

## Run in GKE

To run in GKE, change gatewayClassName in manifests/gateway.yaml to `gke-l7-global-external-managed`. The cluster needs the Gateway API enabled.

```bash
kubectl create namespace exercises
kubectl apply -f manifests/
kubectl apply -f ../ping_pong/manifests/
kubectl get gateway -n exercises
```

View at http://ADDRESS/ after some minutes. Increase the count by making requests to http://ADDRESS/pingpong (See ADDRESS with the last command)
