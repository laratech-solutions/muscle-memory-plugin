# Tablero «Carga y fatiga» (plantilla)

Plantilla de la que parten los tableros que genera la skill `generar-tablero`: un sitio pequeño
en Python ([Streamlit](https://streamlit.io)) que inicia sesión con tu cuenta de Muscle Memory,
consulta la analítica (`/v1/analytics`) y dibuja. Corre en tu computador con Docker.

| Sección | Métrica del servidor | Nota |
| --- | --- | --- |
| Carga diaria | `session_rpe` (Foster 2001) | RPE × minutos; avisa los días con rutina sin RPE o sin duración |
| Monotonía y tensión | `monotony_strain` (Foster 1998) | por semana; las semanas incompletas salen con `partial` |
| ACWR | `acwr` (EWMA 7:28) | **evidencia discutida**: solo contexto; no aparece hasta tener 28 días |

**Regla de oro:** el tablero no calcula nada. Todo sale de `POST /v1/analytics/metrics/{name}`;
cada sección trae su «Cómo se calcula» con la fórmula, las advertencias y las referencias que
devuelve el servidor.

## Cómo entra (OAuth 2.1 + PKCE)

- Es un **cliente público** (sin client secret), registrado por registro dinámico de clientes
  (DCR, *Dynamic Client Registration*).
- Pide solo `analytics:read` (+ `offline_access`). Al entrar ves el permiso «Que un tablero lea
  tus datos de entrenamiento para reportes (solo lectura)» y «Acceso fuera de línea», nada más.
- El token solo sirve en las rutas de analítica: no lee tu perfil ni escribe nada.
- La redirección solo puede ser a `localhost` o `127.0.0.1` (puerto 8501): el tablero corre en
  tu computador, no en un dominio.
- Si eres entrenador, ves a tus alumnos que te dieron el permiso «Ver el mapa»; los demás salen
  como omitidos.

## Correrlo (solo necesitas Docker)

Registrar el tablero (una sola vez; escribe `.streamlit/secrets.toml`, que está en `.gitignore`):

```bash
cd ruta/a/mi-tablero
docker compose run --rm tablero python register.py \
  --issuer https://auth.musclememory.co/realms/muscle-memory \
  --api https://api.musclememory.co --name "Carga y fatiga"
```

- `--name` es lo que verás en la pantalla de permiso.
- `--redirect` por defecto es `http://localhost:8501/`. `--force` registra otro cliente.

Levantarlo:

```bash
docker compose up -d --build   # http://localhost:8501
docker compose logs -f tablero # ver logs
docker compose down            # apagar
```

El «hoy» del rango sale de `TABLERO_TZ` (por defecto `America/Bogota`; el contenedor corre en
UTC). Para otra zona: `TABLERO_TZ=Europe/Madrid docker compose up -d`.

Para quitarle el acceso al tablero: `https://auth.musclememory.co/realms/muscle-memory/account`
→ Aplicaciones → revocar.

## Correr los tests

```bash
cd ruta/a/mi-tablero
docker run --rm -v "$PWD:/src:ro" -w /src python:3.13.18-slim sh -c \
  'pip install --no-cache-dir --root-user-action=ignore -q -r requirements-dev.txt && ruff check --no-cache . && ruff format --check --no-cache . && pytest -q -p no:cacheprovider'
```

En Git Bash (Windows), si Docker no encuentra la ruta, antepón `MSYS_NO_PATHCONV=1`.

## Para hacer un tablero nuevo

1. Copia esta carpeta.
2. Mira qué hay con `GET /v1/analytics/catalog` (o la herramienta `get_analytics_catalog`):
   datasets, dimensiones, medidas y métricas.
3. Cambia `_dashboard()` en `app.py`: usa métricas con nombre cuando existan; si no,
   `POST /v1/analytics/query` (agregados) y deja la interpretación en el servidor.
4. Agrega tests en `tests/` (los de `test_app.py` muestran cómo, sin red).
