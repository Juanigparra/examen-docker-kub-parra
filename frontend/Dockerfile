# Base "unprivileged": ya corre como usuario no-root (uid 101) y escucha en 8080.
# Versión EXACTA (no un tag móvil): build reproducible. Se sube a mano cuando salen parches;
# el gate de Trivy del pipeline avisa si la versión queda vulnerable.
FROM nginx/nginx-unprivileged:1.30.9-alpine

# Único paso como root: parchear paquetes del SO. Después volvemos a non-root.
USER root
# DL3017 (no usar apk upgrade) se ignora a propósito: parchear paquetes del SO reduce CVEs que Trivy bloquearía.
# hadolint ignore=DL3017
RUN apk upgrade --no-cache
USER 101

COPY default.conf /etc/nginx/conf.d/default.conf
COPY index.html style.css app.js /usr/share/nginx/html/

EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD ["wget", "-q", "-O", "/dev/null", "http://127.0.0.1:8080/"]
# (el CMD de nginx ya viene definido en la imagen base)
