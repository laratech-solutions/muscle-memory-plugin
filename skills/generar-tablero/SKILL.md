---
name: generar-tablero
description: Úsala cuando un atleta o un entrenador pida un tablero o sitio de reportes con sus datos de Muscle Memory ("hazme un tablero de mi carga", "un sitio para ver la fatiga de mis alumnos").
---

# Generar un tablero de Muscle Memory

Un tablero es un sitio pequeño en Python (Streamlit) que corre en el computador del usuario con
Docker, inicia sesión con su cuenta de Muscle Memory, consulta `/v1/analytics` y dibuja. La
plantilla está junto a esta skill, en `plantilla/` (tablero «Carga y fatiga»): léela antes de
generar.

## Reglas que no se rompen

1. **El servidor interpreta; el tablero dibuja.** Si existe una métrica con nombre
   (`GET /v1/analytics/catalog` → `metrics`), úsala. No recalcules en pandas lo que el servidor
   ya calcula (session-RPE, monotonía y tensión, e1RM, volumen por zona, ACWR).
2. **Sin métrica con nombre:** usa `POST /v1/analytics/query` en modo `aggregate` (o `rows`
   con tope) y deja en el tablero solo cuentas triviales (sumar, ordenar).
3. **No inventes datos.** Si la métrica pide algo que Muscle Memory no guarda (FC durante la
   sesión, GPS, potencia, fases del sueño…), dilo y propone qué se tendría que registrar. No la
   aproximes en silencio.
4. **Evidencia honesta.** Cada gráfica lleva su «Cómo se calcula» con el `method` que devuelve
   el servidor (fórmula, advertencias, referencias). Si `evidence` es `debated` (por ejemplo,
   ACWR), la advertencia va visible, no escondida.
5. **Solo lectura y mínimo privilegio.** El tablero pide únicamente `analytics:read`
   (+ `offline_access`). Nunca pidas ni imprimas tokens, API keys ni contraseñas. El
   `client_id` no es secreto, pero igual va en `.streamlit/secrets.toml`, fuera de git.
6. **Solo local.** La redirección del login solo puede ser `http://localhost:<puerto>/` o
   `http://127.0.0.1:<puerto>/`. Publicarlo en un dominio no está soportado: si lo piden, dilo.

## Pasos

1. **Entender qué quieren medir.** Una o dos preguntas como máximo: para quién (yo o mis
   alumnos), qué decisión van a tomar con el tablero y en qué rango de tiempo.
2. **Buscar la evidencia** (búsqueda web) si piden algo "con respaldo científico": el método
   original, la fórmula y sus límites conocidos. Cita las fuentes en la sección de método.
3. **Mapear al catálogo** con `get_analytics_catalog`: datasets (sets, sessions, activities,
   zone_sets, soreness, effort, checkins, measurements, meals), dimensiones, medidas, filtros y topes
   (400 días, 50 atletas, 5.000 filas, 2.000 grupos, 30 consultas por minuto). Si algo falta,
   dilo antes de generar.
   `meals` trae un alimento por fila con rangos (`kcal_min`, `kcal_max`…): suma los mínimos y los
   máximos por separado y dibuja la banda, no el punto medio. Compara días solo con
   `day_complete`, y avisa si hay alimentos con el valor vacío (la suma se queda corta).
4. **Probar los datos.** Con `get_metric` o `query_analytics` corre la consulta real para ver
   que trae lo esperado (columnas, días faltantes en `missing`, omitidos en `omitted`).
5. **Generar desde la plantilla.** Copia `plantilla/` a una carpeta nueva del usuario y cambia
   solo `_dashboard()` en `app.py` (y el título). Conserva `mm/oauth.py`, `mm/client.py`,
   `register.py`, el Dockerfile y `compose.yaml`. Versiones fijas en `requirements.txt` (nunca
   rangos abiertos). Toda tabla va con `st.dataframe(..., placeholder=EMPTY)`: un valor vacío
   del servidor se ve «—», no «None»; no lo rellenes con 0 ni con texto.
6. **Tests.** Agrega a `tests/test_app.py` un caso con `AppTest` que reemplace
   `Analytics.metric`/`query` por datos falsos y verifique que se dibuja sin excepciones, que
   aparecen los avisos (días sin RPE, evidencia discutida) y el caso vacío. Corre ruff y pytest
   como dice el README de la plantilla.
7. **Entregar con los comandos exactos**, cada uno con su `cd` (los del README de la
   plantilla): registrar una vez, levantar con `docker compose up -d --build` y abrir
   `http://localhost:8501`. Di qué toca cada uno: el registro crea un cliente en el Keycloak de
   Muscle Memory y escribe `.streamlit/secrets.toml`; `up` solo levanta el contenedor del
   tablero.

## Entrenador sobre alumnos

- `athlete_ids` en el cuerpo de la consulta. Un alumno sin el permiso «Ver el mapa» sale en
  `omitted`: muéstralo como aviso, no como error. `meals` pide otro permiso, «Ver mi alimentación».
- Lo que el servidor no devuelve (alumnos omitidos, datos privados) no se deduce ni se
  aproxima con otros datos.

## Qué no hacer

- No conectar el tablero a una base de datos ni pedir credenciales de administrador.
- No usar API keys en el tablero.
- No generar Excel ni PDF salvo que lo pidan.
