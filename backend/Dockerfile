# Personae — image backend. Python 3.12 (stack validée armée NSG).
FROM python:3.12-slim

# Sorties non bufferisées : les logs sortent en temps réel dans `docker logs`.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

# Les dépendances d'abord : cette couche ne se reconstruit que si
# requirements.txt change, pas à chaque modification de code.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Utilisateur non-root : le conteneur n'a aucune raison de tourner en root.
RUN useradd --create-home --uid 1000 personae \
    && chown -R personae:personae /app
USER personae

EXPOSE 8000

# Healthcheck applicatif : il interroge une route qui vérifie réellement la
# base. Un process vivant n'est pas un service sain (P-HTTP).
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=5 \
    CMD python -c "import urllib.request,sys; r=urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4); sys.exit(0 if r.status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
