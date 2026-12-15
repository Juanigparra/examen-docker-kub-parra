# Examen Final - Front End, API y Base de datos (seguros)

Aplicación de notas de tres capas, empaquetada con imágenes reforzadas en seguridad, orquestada con
Docker Compose y Kubernetes, y construida, escaneada y firmada por un pipeline DevSecOps en GitHub Actions.

```
Navegador ──► Front End (nginx, :8080) ──► API (Flask/gunicorn, :8000) ──► DB (PostgreSQL, :5432)
              red "frontend"               redes "frontend" + "backend"     red "backend" (interna)
```

| Servicio | Imagen (GHCR, pública) | Usuario |
|---|---|---|
| frontend | `ghcr.io/juanigparra/examen-frontend:1.0.0` | 101 (non-root) |
| api | `ghcr.io/juanigparra/examen-api:1.0.0` | 10001 (non-root) |
| db | `ghcr.io/juanigparra/examen-db:1.0.0` | 70 (non-root) |

## Estructura del repositorio

| Ruta | Contenido |
|---|---|
| `docker-compose.yml` | Orquestación local de los 3 servicios |
| `api/`, `frontend/`, `db/` | Código y Dockerfiles de cada servicio |
| `k8s/` | Manifiestos de Kubernetes (ver `k8s/README.md`) |
| `.github/workflows/devsecops.yml` | Pipeline DevSecOps |
| `evidencia/` | Capturas, reportes de escaneo (SARIF), SBOM y verificaciones de firma |
| `docs/bitacora-ia.md` | Bitácora de uso de IA |

## 1. Requisitos

- Docker Engine 24+ o Docker Desktop, con el plugin **Docker Compose v2** (`docker compose version`).
- Puerto **8080** libre en tu máquina.
- Git.

## 2. Instalación

```bash
git clone https://github.com/Juanigparra/examen-docker-kub-parra.git
cd examen-docker-kub-parra
```

## 3. Crear el secreto (obligatorio)

La password de la base de datos **no está en el repositorio ni en el compose**. Se lee desde el
archivo `secrets/db_password.txt`, que está en `.gitignore`. Generá uno aleatorio:

**Linux / macOS**
```bash
mkdir -p secrets
openssl rand -base64 32 | tr -d '\n' > secrets/db_password.txt
chmod 644 secrets/db_password.txt   # los containers corren como non-root y deben poder leerlo
```

**Windows (PowerShell)**
```powershell
New-Item -ItemType Directory -Force secrets | Out-Null
$b = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($b)
[System.IO.File]::WriteAllText("$PWD\secrets\db_password.txt", [Convert]::ToBase64String($b))
```

No tenés que escribir ninguna contraseña: el comando genera una aleatoria. La base de datos la usa para
crear su usuario y la API la lee para conectarse.

## 4. Despliegue

**Opción A: usar las imágenes publicadas en GHCR**
```bash
docker compose pull
docker compose up -d
```

**Opción B: construir las imágenes localmente**
```bash
docker compose up -d --build
```

Esperá unos segundos hasta que `docker compose ps` muestre los tres servicios en `healthy`.

## 5. Uso y verificación

- Abrí **http://localhost:8080**, escribí una nota y guardala: debe aparecer en la lista.
- Estado: `docker compose ps`
- Logs: `docker compose logs -f api`

## 6. Medidas de seguridad aplicadas

| Medida | Dónde | Para qué |
|---|---|---|
| Usuario non-root (`user:`) | los 3 servicios | Un compromiso del proceso no da root |
| `read_only: true` + `tmpfs` | los 3 servicios | El atacante no puede modificar el filesystem |
| `cap_drop: [ALL]` | los 3 servicios | Sin capabilities de Linux |
| `no-new-privileges` | los 3 servicios | Bloquea escalada vía setuid |
| Secretos por archivo (`secrets:`) | api, db | Sin passwords en texto plano ni en variables de entorno |
| Dos redes; `backend` es `internal` | db, api | El front no puede hablar con la DB; la DB no sale a internet |
| Puerto publicado solo en `127.0.0.1` | frontend | No queda expuesto a la red local |
| Límites de memoria y procesos | los 3 servicios | Mitiga abuso de recursos |
| `depends_on` con healthcheck | api, frontend | Arranque ordenado |

## 7. Verificar las imágenes (firma y SBOM)

Las imágenes se firman en el pipeline con **cosign en modo keyless**: no hay llave privada; la identidad
es el propio workflow de este repositorio (OIDC de GitHub). Cualquiera puede verificarlo.

Requisito: [cosign](https://docs.sigstore.dev/cosign/system_config/installation/) (`winget install sigstore.cosign` en Windows).

**Verificar la firma (por tag)**
```bash
cosign verify ghcr.io/juanigparra/examen-api:1.0.0 --certificate-identity "https://github.com/Juanigparra/examen-docker-kub-parra/.github/workflows/devsecops.yml@refs/heads/main" --certificate-oidc-issuer https://token.actions.githubusercontent.com
```
Repetir con `examen-frontend` y `examen-db`. Cosign avisa que usó un tag; para máxima precisión usá el digest.

**Verificar por digest** (recomendado: un digest identifica una imagen exacta)
```bash
docker buildx imagetools inspect ghcr.io/juanigparra/examen-api:1.0.0     # copiar el valor de "Digest:"
cosign verify ghcr.io/juanigparra/examen-api@sha256:<DIGEST> --certificate-identity "https://github.com/Juanigparra/examen-docker-kub-parra/.github/workflows/devsecops.yml@refs/heads/main" --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

**Verificar el SBOM firmado** (SPDX, generado con Syft y adjuntado a la imagen)
```bash
cosign verify-attestation ghcr.io/juanigparra/examen-api:1.0.0 --type spdxjson --certificate-identity "https://github.com/Juanigparra/examen-docker-kub-parra/.github/workflows/devsecops.yml@refs/heads/main" --certificate-oidc-issuer https://token.actions.githubusercontent.com
```
Los SBOM en formato SPDX JSON también están en `evidencia/sbom/`.

Si la verificación pasa, queda demostrado que la imagen fue construida y firmada por el workflow
`devsecops.yml` de este repositorio en la rama `main`. Los digests vigentes de la versión entregada
están en `evidencia/digests.txt`.

## 8. Pipeline DevSecOps

El workflow `.github/workflows/devsecops.yml` corre en cada push y puede lanzarse a mano:

1. **gitleaks**: busca secretos en todo el historial.
2. **hadolint** (Dockerfiles) y **kube-linter** (manifiestos).
3. **Build** de las 3 imágenes y **Trivy**: el build **falla** ante vulnerabilidades CRITICAL/HIGH con
   corrección disponible (`--ignore-unfixed`). El reporte SARIF se guarda como artefacto del run.
4. Solo en `main` y solo si todo pasó: push a GHCR de la misma imagen escaneada, **SBOM** (Syft, SPDX)
   y **firma** con cosign.

Las actions de terceros están fijadas por SHA de commit (no por tag), para evitar ataques a la cadena
de suministro como el sufrido por `trivy-action` en marzo de 2026.

Cambios que solo tocan documentación (`*.md`, `docs/`, `evidencia/`) no disparan el pipeline, para no
republicar imágenes ni cambiar sus digests.

## 9. Kubernetes

Ver [`k8s/README.md`](k8s/README.md): namespace con Pod Security Standards `restricted`, NetworkPolicy
con default deny y despliegue en un cluster local (kind + Calico).

## 10. Detener y limpiar

```bash
docker compose down        # detiene y elimina containers y redes (conserva los datos)
docker compose down -v     # además borra el volumen de la base de datos
```

> Si cambiás la password en `secrets/db_password.txt` después del primer arranque, ejecutá
> `docker compose down -v`: PostgreSQL guarda la password al inicializar el volumen.

## 11. Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `secrets/db_password.txt: no such file` | No creaste el secreto (sección 3). |
| `db` se reinicia o queda `unhealthy` | `docker compose logs db`. Si cambiaste la password, `docker compose down -v`. |
| `Permission denied` leyendo el secreto (Linux) | `chmod 644 secrets/db_password.txt`. |
| `port is already allocated` | Hay algo usando el 8080. Cambialo en el compose: `"127.0.0.1:8081:8080"`. |
| `cosign verify`: `no signatures found` | Revisá el nombre de la imagen y que uses la identidad exacta de la sección 7. |
