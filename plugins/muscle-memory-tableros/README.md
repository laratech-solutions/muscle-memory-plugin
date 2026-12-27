# Muscle Memory: tableros

Skill `generar-tablero`: Claude genera un tablero de reportes en Python (Streamlit) que corre en tu
computador con Docker y lee tu analítica de Muscle Memory en modo solo lectura. Trae su plantilla en
`skills/generar-tablero/plantilla/`.

Usa el conector del plugin `muscle-memory`: instala ese primero.

Qué se conecta a dónde: al levantarlo, Docker descarga la imagen de Python y las librerías de PyPI
(versiones fijas), registra el tablero en `auth.musclememory.co` y lee de `api.musclememory.co`.
Queda en `localhost`, sin publicarse.

No está en el directorio de Claude, que solo acepta código de organizaciones verificadas: se instala
desde el catálogo `laratech`.
