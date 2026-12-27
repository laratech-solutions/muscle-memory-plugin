# Plantilla: corre el tablero en http://localhost:8501 (Keycloak solo acepta redirecciones
# locales para los tableros; ADR-0054). Con versiones fijas, como el resto del proyecto.
FROM python:3.13.18-slim
WORKDIR /app
RUN useradd --create-home --uid 10001 tablero
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chown=10001 mm ./mm
COPY --chown=10001 app.py register.py ./
COPY --chown=10001 .streamlit/config.toml ./.streamlit/config.toml
USER 10001
EXPOSE 8501
HEALTHCHECK CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8501/_stcore/health')"]
CMD ["streamlit", "run", "app.py", "--server.address=0.0.0.0"]
