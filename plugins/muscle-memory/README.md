# Muscle Memory para Claude

Conecta tu memoria de entrenamiento de [Muscle Memory](https://musclememory.co) (mapa corporal de
molestias y esfuerzo, rutinas, mediciones, alimentación, equipo y la relación entrenador–alumno) y
trae skills para que el asistente la use bien. Necesitas una cuenta de Muscle Memory.

## Qué trae

- **Conector de Muscle Memory.** Servidor MCP (Model Context Protocol) remoto. Entras con tu cuenta
  por OAuth: no tienes que copiar ninguna clave.
- **Guiar una sesión de entrenamiento.** Check-in, plan, un ejercicio a la vez (armado, señales,
  respiración y cuándo parar) y registro de lo que cuentes.
- **Registrar comidas.** Le mandas la foto de un plato o le cuentas qué comiste y lo registra por
  alimento, con rangos en vez de cifras exactas. La foto no se guarda y no da dietas.
- **Revisar la técnica.** Te explica cómo te salió una serie que analizaste con la app (por ahora, la
  sentadilla con barra): qué error se repite, cuánto creerle y qué probar la próxima vez. El video se
  analiza en el teléfono y no se sube.
- **Privacidad de los datos de salud.** Cuando compartes un examen, un medicamento o una condición,
  te pregunta una sola vez qué puede ver tu entrenador y respeta lo que decidas.

## Cómo se usa

No tienes que llamar las skills: Claude las usa cuando aplican. Por ejemplo: «empecemos el
entrenamiento», «este fue mi almuerzo», «¿cómo me salió la sentadilla?» o «te paso mi examen de sangre».

La primera vez se abre el inicio de sesión de Muscle Memory (correo o Google) y la pantalla de
permisos. Puedes quitarle el acceso cuando quieras en «Apps conectadas», en la web.

Si ya tenías el conector de Muscle Memory en Claude, puedes verlo dos veces: los dos apuntan al mismo
servidor y a la misma cuenta. Deja activo solo uno.

## Privacidad

- El plugin son instrucciones y la dirección del conector: no trae programas ni guarda nada en tu
  computador.
- Tus datos van y vienen solo entre tu asistente y `api.musclememory.co`; el inicio de sesión es en
  `auth.musclememory.co`.
- Tus datos de salud son privados frente a tu entrenador por defecto. Lo que comes tampoco lo ve,
  salvo que le des ese permiso aparte.
- Muscle Memory es para mayores de 18 años y no reemplaza a un profesional de la salud.

[Ayuda](https://musclememory.co/ayuda/claude) ·
[Política de privacidad (Privacy Policy)](https://musclememory.co/privacidad) ·
[Términos](https://musclememory.co/terminos)

MIT © Laratec SAS.
