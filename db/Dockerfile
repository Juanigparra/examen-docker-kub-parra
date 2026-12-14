FROM postgres:16-alpine

# 1) Parchea el SO.
# 2) Borra gosu: solo sirve para bajar de root a postgres, y nosotros ya
#    arrancamos como postgres, así que es superficie de ataque (y CVEs) innecesaria.
USER root
# DL3017 (no usar apk upgrade) se ignora a propósito: parchear paquetes del SO reduce CVEs que Trivy bloquearía.
# hadolint ignore=DL3017
RUN apk upgrade --no-cache && rm -f /usr/local/bin/gosu

# Scripts que Postgres ejecuta SOLO la primera vez (con el data dir vacío)
COPY init.sql /docker-entrypoint-initdb.d/init.sql

# uid 70 = usuario "postgres" en la variante alpine
USER 70
EXPOSE 5432
HEALTHCHECK --interval=30s --timeout=3s --retries=5 \
  CMD ["sh", "-c", "pg_isready -U \"${POSTGRES_USER:-postgres}\""]
