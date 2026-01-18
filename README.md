# CRUD-ON-Read-Write-PGSQL

This project deploys a Postgres **primary + replicas** setup on Kubernetes and a `user-crud-app` that:

- Sends **writes** to the primary (via a write service)
- Sends **reads** to replicas (via a read service)

It also exposes the app using **ingress-nginx**, and (optionally) fronts it with an **internet-facing AWS ALB** so you can access it publicly.

## What’s running (high level)

### Database

- **Primary** Postgres StatefulSet (`postgres-primary`)
- **Replica** Postgres StatefulSet (`postgres-replica`)

Services typically used:

- `postgres-write` → points to primary (for writes)
- `postgres-read` → points to replicas (for reads)

### Application

- `user-crud-app` Deployment + Service
- App listens on container port `8000` and is exposed via Service port `80` → targetPort `8000`

The app is configured with environment variables like:

- `PGHOST=postgres-write.psc.svc.cluster.local`
- `PGHOST_READ=postgres-read.psc.svc.cluster.local`

### Ingress / exposure

There are two layers (by design):

1) **NGINX Ingress (internal cluster routing):**
	- Ingress: `psc/user-crud-nginx`
	- IngressClass: `nginx`
	- Routes `/` → `Service/psc/user-crud-app:80`

2) **Public entrypoint (optional): AWS ALB → ingress-nginx controller:**
	- Ingress: `ingress-nginx/alb-public-front`
	- IngressClass: `alb`
	- Routes `/` → `Service/ingress-nginx/ingress-nginx-controller:80`
	- From there, nginx routes to your `psc/user-crud-nginx` rule.

This pattern is useful when your original nginx load balancer is internal-only, and you want a clean, internet-facing ALB as the external entrypoint.

## How traffic flows

Public user:

`Internet → ALB (alb-public-front) → ingress-nginx-controller Service → nginx Ingress rules → user-crud-app Service → pod`

App database:

- `WRITE API → postgres-write → primary`
- `READ API → postgres-read → replicas`

## Deploy (typical)

The exact manifest paths in your workspace may vary, but the common flow is:

1) Create namespace

- `kubectl apply -f ../00-namespace.yaml`

2) Create secret + configs

- `kubectl apply -f ../01-secret.yaml`
- `kubectl apply -f ../02-config-primary.yaml`
- `kubectl apply -f ../03-config-replica.yaml`

3) Create services + statefulsets

- `kubectl apply -f ../04-services.yaml`
- `kubectl apply -f ../05-statefulset-primary.yaml`
- `kubectl apply -f ../06-statefulset-replica.yaml`

4) Deploy app + ingress

- `kubectl apply -f ../07-crud-client.yaml`
- `kubectl apply -f ../user-crud-app/k8s/`

5) (Optional) Create public ALB front ingress

- `kubectl apply -f ../user-crud-app/k8s/alb-public-front-ingress.yaml`

## Quick verification

### Check pods/services/endpoints

- `kubectl get pods -n psc -o wide`
- `kubectl get svc -n psc -o wide`
- `kubectl get endpoints -n psc -o wide`

### Verify app from inside cluster

- `kubectl run -n psc curltest --image=curlimages/curl:8.5.0 --rm -i --restart=Never -- \
  curl -sv http://user-crud-app.psc.svc.cluster.local/ -o /dev/null`

### Verify public ingress

- `kubectl get ingress -n ingress-nginx alb-public-front -o wide`
- `kubectl get ingress -n psc user-crud-nginx -o wide`

Then test from your laptop:

- `curl -v http://<PUBLIC_ALB_DNS>/`

## Troubleshooting (what to do when “ALB DNS doesn’t work”)

Use this order to isolate the layer that is broken:

1) **DNS**
	- `dig <lb-dns>`
	- If it resolves to **private IPs** (like `192.168.x.x`), it’s an **internal** LB and won’t be reachable from your laptop.

2) **Connectivity**
	- `curl -v http://<lb-dns>/`
	- Timeout usually means: security group, NACL, subnet routing, or “LB is internal”.

3) **Kubernetes routing**
	- `kubectl describe ingress -n <ns> <name>` (events + backends)
	- `kubectl get endpoints -n <ns> <service>` (must show pod IPs)

4) **In-cluster sanity checks**
	- If in-cluster curl works but laptop curl fails → it’s almost always VPC / LB scheme / security groups.

## Notes

- If you want host-based routing (e.g., `api.example.com`), add a `host:` rule to the nginx Ingress and point Route53 (or another DNS) at the public ALB.

