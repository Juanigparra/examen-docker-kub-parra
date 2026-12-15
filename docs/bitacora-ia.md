# Bitácora de uso de IA

**Herramienta:** Claude (Anthropic), en la interfaz de chat. **Período:** diciembre de 2026.

**Regla de higiene:** no se enviaron secretos ni datos sensibles en los prompts. La password de la base de
datos se genera de forma aleatoria en la máquina local (`secrets/db_password.txt`, ignorado por git) y nunca
se pegó en el chat. Solo se compartieron salidas de comandos sin credenciales (IDs de containers, versiones,
tablas de Trivy, digests públicos).

**Criterio general:** acepté una propuesta solo si pude verificarla con una herramienta o con evidencia propia
(lint, Trivy, `docker compose ps`, `nginx -v`, `cosign verify`). Cuando la verificación contradijo a la IA,
prevaleció la evidencia.

## 1. Tabla de decisiones

| # | Prompt (resumen) | Salida de la IA | Decisión | Justificación |
|---|---|---|---|---|
| 1 | Dockerfiles seguros de las 3 imágenes | Multi-stage, non-root con UID numérico, `.dockerignore`, `HEALTHCHECK`, `python:3.12-alpine3.21`, `nginxinc/nginx-unprivileged:1.28-alpine`, `postgres:16-alpine` sin `gosu` | Modificada | Las bases y el `HEALTHCHECK` tenían problemas, ver casos A, B y C |
| 2 | Docker Compose con secretos y hardening | `secrets:` por archivo, `read_only`, `cap_drop: ALL`, `no-new-privileges`, red `backend` interna, puerto en `127.0.0.1` | Aceptada | Lo verifiqué: escritura bloqueada en la API (`Read-only file system`), el front no resuelve la DB (`bad address`) y la password no aparece en `docker compose config` |
| 3 | Manifiestos de Kubernetes con PSS restricted y NetworkPolicy | Namespace `restricted`, StatefulSet para la DB, default deny + reglas front→api→db, Secret fuera del repo | Aceptada | `kube-linter` sin errores y los 5 pods quedaron `Running` en kind sin ser rechazados por Pod Security |
| 4 | Falló `kind create cluster` log de error | Diagnóstico: el motor de Docker Desktop no respondía (error 500); pidió reiniciarlo y repetir los comandos de a un bloque | Aceptada | Era la causa raíz; el resto de los errores eran consecuencia |
| 5 | Pipeline de GitHub Actions con los controles del enunciado | Workflow con gitleaks, hadolint, kube-linter, Trivy con gate, SBOM con Syft y cosign keyless, permisos mínimos | Modificada| Validado con `actionlint`; los ajustes surgieron de los casos B, C, D y E |
| 6 | El gate bloqueó el frontend (tabla de Trivy) | Cambiar a `nginx/nginx-unprivileged:1.30-alpine`, afirmando que ese tag ya apuntaba a la versión corregida | Rechazada | Trivy volvió a bloquear (nginx 1.30.6-r1); la afirmación se basaba en un comentario de un foro |
| 7 | Volvió a fallar; yo comprobé que la imagen local traía 1.30.9 | Imagen oficial `nginx:1.30-alpine-slim` con `nginx.conf` propio | Rechazada | `nginx -v` y `apk list` mostraron 1.30.9-r1 en la imagen unprivileged: la hipótesis de la IA era incorrecta. Fijé la versión exacta `1.30.9-alpine` y agregué `pull: true` al build |
| 8 | `cosign verify` falló  la instalación | Verificar la instalación de Cosign en Windows	Comprobar la instalación mediante cosign version` | Aceptada |Se ejecutó el comando localmente y se verificó que Cosign estaba instalado y disponible desde PowerShell


## 2. Casos en que la IA propuso algo inseguro o incorrecto

**A. Imagen base sin soporte de seguridad.**
La IA propuso `python:3.12-alpine3.21` para la API. Alpine 3.21 terminó su soporte el 1/11/2026, así que
la base ya no recibía parches y, combinada con `--ignore-unfixed`, un escaneo habría ocultado CVEs sin
corrección en lugar de mostrarlos. *Cómo se detectó:* al armar el pipeline se pidió verificar versiones
vigentes y la búsqueda mostró la fecha de fin de vida. *Corrección:* `python:3.12-alpine3.23`.

**B. `HEALTHCHECK` en formato shell.**
La IA escribió `HEALTHCHECK CMD ... || exit 1`. *Cómo se detectó:* hadolint, ejecutado localmente antes de
subir, reportó DL3025. Habría roto el primer job del pipeline. *Corrección:* formato JSON.

**C. Base del frontend atrasada.**
La IA propuso `nginxinc/nginx-unprivileged:1.28-alpine`, con nginx 1.28.2. *Cómo se detectó:* el gate de
Trivy del pipeline bloqueó la imagen con 19 CVEs de nginx (6 CRITICAL y 13 HIGH); el build no se publicó.
*Corrección:* ver casos 6 y 7 de la tabla.

**D. Diagnósticos incorrectos, dos veces.**
La IA sostuvo primero que el tag `1.30-alpine` ya estaba corregido y después que la imagen unprivileged
estaba "atrasada". *Cómo se detectó:* contrasté ambas afirmaciones con evidencia propia
(`nginx -v` y `apk list -I nginx` dentro de la imagen), que mostró 1.30.9-r1. Por eso la causa de que CI
haya visto una versión vieja se mitigó (versión exacta y `pull: true`) pero **no quedó determinada con
certeza**; lo dejo documentado así.

**E. Riesgo de cadena de suministro en las actions.**
El enfoque habitual de referenciar actions por tag (por ejemplo la de Trivy) es inseguro: en marzo de 2026
reasignaron casi todos los tags de `aquasecurity/trivy-action` a código que robaba credenciales. *Cómo se
detectó:* búsqueda previa a escribir el workflow. *Corrección:* todas las actions fijadas por SHA de commit
(con la versión en un comentario), Trivy v0.35.0 (la que el advisory oficial indica como segura) y
Dependabot para actualizarlas.
  