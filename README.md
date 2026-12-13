# Examen Final - Front End, API y Base de datos (seguros)

Aplicación de notas de tres capas, empaquetada con imágenes reforzadas en seguridad y
orquestada con Docker Compose (y, más adelante, Kubernetes).

```
Navegador ──► Front End (nginx, :8080) ──► API (Flask/gunicorn, :8000) ──► DB (PostgreSQL, :5432)
              red "frontend"               redes "frontend" + "backend"     red "backend" (interna)
```

| Servicio | Imagen | Usuario |
|---|---|---|
| frontend | `ghcr.io/juanigparra/examen-frontend:1.0.0` | 101 (non-root) |
| api | `ghcr.io/juanigparra/examen-api:1.0.0` | 10001 (non-root) |
| db | `ghcr.io/juanigparra/examen-db:1.0.0` | 70 (non-root) |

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

## 7. Detener y limpiar

```bash
docker compose down        # detiene y elimina containers y redes (conserva los datos)
docker compose down -v     # además borra el volumen de la base de datos
```

> Si cambiás la password en `secrets/db_password.txt` después del primer arranque, ejecutá
> `docker compose down -v`: PostgreSQL guarda la password al inicializar el volumen.

## 8. Problemas frecuentes

| Síntoma | Causa y solución |
|---|---|
| `secrets/db_password.txt: no such file` | No creaste el secreto (sección 3). |
| `db` se reinicia o queda `unhealthy` | `docker compose logs db`. Si cambiaste la password, `docker compose down -v`. |
| `Permission denied` leyendo el secreto (Linux) | `chmod 644 secrets/db_password.txt`. |
| `port is already allocated` | Hay algo usando el 8080. Cambialo en el compose: `"127.0.0.1:8081:8080"`. |
