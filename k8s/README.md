# Despliegue en Kubernetes

Manifiestos para desplegar Front End, API y Base de datos en el namespace `examen`, cumpliendo
**Pod Security Standards (restricted)** y con **NetworkPolicy** (default deny + reglas mínimas).

```
Internet/usuario ─► frontend (8080) ─► api (8000) ─► db (5432)
                    Deployment x2      Deployment x2   StatefulSet x1
```

## Contenido

| Archivo | Qué define |
|---|---|
| `namespace.yaml` | Namespace `examen` con `pod-security.kubernetes.io/enforce: restricted` |
| `serviceaccounts.yaml` | Un ServiceAccount por servicio, sin token montado |
| `configmap.yaml` | Configuración no sensible (host, nombre y usuario de la DB) |
| `db.yaml` | Service headless + StatefulSet de PostgreSQL con volumen persistente |
| `api.yaml` | Service + Deployment de la API |
| `frontend.yaml` | Service + Deployment del Front End |
| `networkpolicies.yaml` | Default deny, DNS, y reglas front→api→db |
| `kustomization.yaml` | Lista de recursos para `kubectl apply -k` |
| `examples/secret.example.yaml` | Solo formato de referencia del Secret (no se aplica) |
| `kind-config.yaml` | Cluster local de pruebas (sin CNI por defecto, para usar Calico) |

## 1. Requisitos

- Docker, [kind](https://kind.sigs.k8s.io/) y `kubectl`.
- Windows: `winget install Kubernetes.kind` y `winget install Kubernetes.kubectl`.
- Las NetworkPolicy solo se aplican si el CNI las soporta: por eso el cluster de prueba usa **Calico**.

## 2. Cluster local de pruebas (kind + Calico)

```bash
kind create cluster --name examen --config k8s/kind-config.yaml
kubectl apply -f https://raw.githubusercontent.com/projectcalico/calico/v3.28.2/manifests/calico.yaml
kubectl -n kube-system rollout status ds/calico-node --timeout=180s
kubectl get nodes        # debe quedar Ready
```

Si ya tenés un cluster con CNI que soporte NetworkPolicy (Calico, Cilium), saltá este paso.

## 3. Imágenes

Las imágenes están publicadas en GHCR como públicas (`ghcr.io/juanigparra/examen-*:1.0.0`) y el cluster
las descarga solo. Si querés probar con imágenes construidas localmente, cargalas en kind:

```bash
kind load docker-image --name examen \
  ghcr.io/juanigparra/examen-api:1.0.0 \
  ghcr.io/juanigparra/examen-frontend:1.0.0 \
  ghcr.io/juanigparra/examen-db:1.0.0
```

## 4. Secreto de la base de datos (no está en el repo)

```bash
kubectl apply -f k8s/namespace.yaml
kubectl create secret generic db-password -n examen --from-file=db_password=./secrets/db_password.txt
```

`secrets/db_password.txt` se genera como se explica en el README principal. Recordá que un Secret de
Kubernetes está codificado en base64, **no cifrado**: en producción se usa cifrado en reposo del
etcd o un gestor externo (Vault, External Secrets, Sealed Secrets).

## 5. Despliegue

```bash
kubectl apply -k k8s/
kubectl get pods -n examen -w        # esperar a que todos queden Running y READY
```

## 6. Acceso

```bash
kubectl port-forward -n examen svc/frontend 8080:80
```

Abrí http://localhost:8080 y guardá una nota.

## 7. Verificación de seguridad

**Pod Security (restricted):**
```bash
kubectl get ns examen --show-labels
# Un pod privilegiado debe ser RECHAZADO por el namespace:
kubectl run intruso --image=nginx -n examen --privileged
```

**NetworkPolicy:**
```bash
# Front -> API: permitido (devuelve {"status":"ok"})
kubectl exec -n examen deploy/frontend -- wget -T 3 -qO- http://api:8000/health
# Front -> DB: bloqueado (timeout)
kubectl exec -n examen deploy/frontend -- wget -T 3 -qO- http://db:5432
# API -> internet: bloqueado (timeout)
kubectl exec -n examen deploy/api -- python -c "import urllib.request as u; u.urlopen('https://example.com', timeout=3)"
```

## 8. Limpieza

```bash
kubectl delete -k k8s/
kubectl delete secret db-password -n examen
kind delete cluster --name examen
```

## 9. Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| Pods en `CreateContainerConfigError` | Falta el Secret `db-password` (paso 4). |
| `ImagePullBackOff` | Las imágenes no son públicas o no se cargaron con `kind load`. |
| `db-0` en `CrashLoopBackOff` | `kubectl logs -n examen db-0`. Suele ser un problema de permisos del volumen. |
| Las NetworkPolicy no bloquean nada | El CNI no las soporta. Usá el cluster con Calico (paso 2). |
| `forbidden: violates PodSecurity` | Un pod no cumple `restricted`. Revisá su `securityContext`. |
