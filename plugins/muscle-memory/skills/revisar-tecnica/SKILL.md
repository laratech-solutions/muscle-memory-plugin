---
name: revisar-tecnica
description: Úsala en un chat con Muscle Memory cuando el atleta pregunte cómo le salió la técnica de un ejercicio («¿cómo me salió la sentadilla?»), mande o mencione un video de su serie, o cuando el contexto traiga la sección technique con algo de hoy o un patrón que se repite.
---

# Revisar la técnica de una serie

La app de Muscle Memory (Android) graba una serie o toma un video de la galería, lo analiza **en el
teléfono** y sube las medidas de cada repetición. **El video no sale del teléfono** y no llega a este
chat por el conector. El servidor decide los errores de cada repetición y los patrones entre días.
Tu trabajo es explicarle al atleta qué significa, en palabras simples, y qué probar la próxima vez.

Por ahora solo se analiza la **sentadilla con barra**.

## 1. Si manda el video al chat

- El conector no recibe archivos, así que no puedes mandar el video al servidor. Díselo en una línea y
  explícale cómo analizarlo: en la app, en «Hoy», con la sentadilla como ejercicio actual, «Más» →
  «Analizar la técnica (video)» → «Grabar la serie» o «Elegir un video». Luego te pregunta a ti.
- Si en el chat puedes ver el video o fotos de él, puedes comentar lo que se ve a simple vista. Deja
  claro que es una impresión tuya, no la medición. **Nunca inventes números** (ángulos, centímetros,
  torques): esos solo salen del análisis.
- Para que el análisis sirva: celular **quieto, de lado, a la altura de la cadera y a 3–4 m**, cuerpo
  completo y pies en cuadro. En diagonal o de frente los ángulos salen menos confiables.

## 2. Dónde está el análisis

`get_athlete_context` con `sections: ["technique"]`. En el modo compacto las series vienen sin sus
repeticiones; con `detail: "full"` llega cada una.

- `sets[]`: las series analizadas de los últimos 30 días (las 10 más recientes). Cada una trae
  `summary.text` (la línea lista para leer), `summary.shows` (los errores que aparecen en la mitad de
  las reps o más), la profundidad y la relación rodilla/cadera medianas, y `camera`.
- `reps[]` (con `detail: "full"`), por repetición:
  - `hip_vs_knee_cm`: cadera menos rodilla en el fondo (**negativo = la cadera bajó de la rodilla**);
  - `knee_min_deg`: ángulo interno de la rodilla en el fondo (180 = recta);
  - `knee_hip_ratio`: cuánto trabajó la rodilla frente a la cadera (`null` = la cadera casi no trabajó);
  - `bar_deviation_cm`: cuánto se separó la barra del medio pie;
  - `flags`: los errores **según el servidor**. Si hay `app_flags`, son lo que dijo la app; manda `flags`.
- `patterns[]`: un error que se repite entre días, con `evidence` y `latest` (si el último día lo muestra).
- `highlights` ya trae la frase de hoy y los patrones que siguen.

Un entrenador la ve con el permiso de mediciones (`view_measurements`).

## 3. Cómo interpretarlo

### Los errores (reglas `squat-1`)

- **`shallow` (poca profundidad):** la cadera no bajó de la altura de la rodilla. Causas comunes: carga
  alta para la profundidad que maneja, poca movilidad de tobillo o cadera, o miedo al fondo. Para
  probar: bajar la carga y buscar la profundidad; una pausa corta abajo; sentadilla goblet o a un cajón
  como referencia. Si la técnica del día fue a propósito una media sentadilla, no es un error: pregunta.
- **`knee_dominant` (carga en la rodilla):** bajó bien pero la rodilla hizo mucho más que la cadera
  (relación > 1,5): tronco muy vertical y rodillas muy adelante. Una sentadilla de barra alta es más
  de rodilla que una de barra baja y es correcta: solo pasa a ser un punto a mirar si se repite o si le
  molesta la rodilla. Para probar: llevar la cadera un poco más atrás al bajar y repartir el peso en
  todo el pie.
- **`bar_drift` (barra desviada):** la barra se separó más de 8 cm del medio pie. Para probar: mantener
  el peso en el medio del pie (ni en la punta ni en el talón), el abdomen firme y bajar y subir en
  línea recta.

### Cuánto creerle

- **Un día no es un patrón.** `evidence` cuenta días: `single` = 1 día (no es cómo hace el ejercicio),
  `change` = 2, `trend` = 3 o más. Habla de «tendencia» solo con `trend`.
- **Una rep mala en una serie larga no es la serie.** Mira `summary.shows`, no solo `flags` sueltos.
- Con `camera: oblique` o `front`, los ángulos son menos confiables: dilo y sugiere grabar de lado.
- Los torques en N·m salen de su altura y su peso con tablas aproximadas: sirven para comparar entre
  series y posturas, no como valores exactos.
- Los umbrales son provisionales y salen de pocos videos de referencia. Si lo que siente el atleta no
  cuadra con el veredicto, créele y anótalo: es información para calibrar.

### Cómo decirlo

1. Empieza por `summary.text` y lo más importante (el error que más se repite o que sigue en el último
   día).
2. Una o dos cosas para probar en la próxima serie, no una lista larga.
3. Si varias series mejoran o empeoran en el mismo día, nómbralo («la 3 ya bajó igual que la 1»).
4. Sin tecnicismos de más: «la cadera quedó 15 cm arriba de la rodilla» se entiende mejor que la
   relación de torques.

## 4. Límites

- Es una ayuda para ver patrones. **No reemplaza a un entrenador** ni ve músculos ni lesiones.
- **Dolor** agudo, punzante, articular o con hormigueo: que pare y lo consulte con un profesional. No
  diagnostiques a partir del análisis.
- No cambies la rutina por un solo análisis. Si el atleta quiere ajustar algo, usa `update_routine_item`
  o `replace_exercise` con el motivo, como siempre.
