# Muscle Memory para Claude

Plugins de [Muscle Memory](https://musclememory.co) para Claude: conectan tu memoria de
entrenamiento (mapa corporal de molestias y esfuerzo, rutinas, mediciones, alimentación, equipo y la
relación entrenador–alumno) y traen skills para que el asistente la use bien.

Este repositorio solo tiene instrucciones (skills), la dirección del conector y la plantilla
de los tableros. Ningún dato tuyo vive aquí: todo queda en tu cuenta de Muscle Memory y el asistente
lo lee con tu permiso.

## Qué trae

Son dos plugins. `muscle-memory` es el principal; `muscle-memory-tableros` es opcional y va aparte
porque trae código, y el directorio de Claude solo lo acepta de organizaciones verificadas.

| Componente | Qué hace |
| --- | --- |
| Conector `muscle-memory` | Servidor MCP (*Model Context Protocol*) en `https://api.musclememory.co/mcp`. Entra con tu cuenta por OAuth: no necesitas API key. |
| Skill `guiar-sesion-entrenamiento` | Te guía en una sesión en vivo: check-in, plan, un ejercicio a la vez (armado, cues, respiración, bandera roja) y registro de lo que cuentes. |
| Skill `registrar-comidas` | Le mandas la foto de un plato o le cuentas qué comiste y lo registra por alimento, con rangos en vez de cifras exactas. Corrige, cierra el día cuando confirmas que anotaste todo y cambia tu objetivo. La foto no se guarda y no da dietas. |
| Skill `revisar-tecnica` | Te explica en palabras simples cómo te salió la técnica de una serie que analizaste en la app (por ahora, la sentadilla): qué error se repite, cuánto creerle y qué probar la próxima vez. El video no sale del teléfono. |
| Skill `privacidad-datos-salud` | Cuando compartes un examen, un medicamento o una condición médica, te pregunta una sola vez qué puede ver tu entrenador y respeta lo que decidas. Del lado del entrenador, explica los avisos privados sin especular. |
| Skill `generar-tablero` (plugin `muscle-memory-tableros`) | Genera un tablero de reportes en Python (Streamlit) que corre en tu computador con Docker y lee tu analítica en modo solo lectura. Trae su plantilla. |

## Instalarlo en Claude Code

Dentro de Claude Code:

```text
/plugin marketplace add laratech-solutions/muscle-memory-plugin
/plugin install muscle-memory@laratech
/plugin install muscle-memory-tableros@laratech
```

- El primer comando registra este repositorio como catálogo (*marketplace*) con el nombre
  `laratech`. No instala nada todavía.
- El segundo instala el plugin `muscle-memory` de ese catálogo: cuatro skills y el conector.
- El tercero es opcional: agrega la skill de los tableros. Si ya tenías la versión 1.1 o anterior y
  los usas, instálalo: desde la 1.2 van aparte.

Luego conecta tu cuenta:

```text
/mcp
```

Elige `muscle-memory` → *Authenticate*. Se abre el navegador con el inicio de sesión de Muscle
Memory (correo o Google) y la pantalla de permisos; al aceptar, vuelves a Claude Code ya
conectado. Para quitarle el acceso después: `https://auth.musclememory.co/realms/muscle-memory/account`
→ Aplicaciones.

Desde la terminal también sirve:

```bash
claude plugin marketplace add laratech-solutions/muscle-memory-plugin
claude plugin install muscle-memory@laratech
```

### Usarlo

No tienes que llamar las skills: Claude las usa sola cuando aplica («empecemos el
entrenamiento», «este fue mi almuerzo», «¿cómo me salió la sentadilla?», «te paso mi examen de sangre»,
«hazme un tablero de mi carga»). Si quieres llamarlas a mano, van con el nombre del plugin delante:

```text
/muscle-memory:guiar-sesion-entrenamiento
/muscle-memory:registrar-comidas
/muscle-memory:revisar-tecnica
/muscle-memory:privacidad-datos-salud
/muscle-memory-tableros:generar-tablero
```

### Actualizar y desinstalar

```text
/plugin marketplace update laratech
/plugin uninstall muscle-memory@laratech
/plugin uninstall muscle-memory-tableros@laratech
```

## Si ya tienes el conector de Muscle Memory en claude.ai

Si agregaste Muscle Memory como conector en claude.ai (desde el directorio o con
«Agregar conector personalizado»), Claude Code también lo trae de tu cuenta. Con el plugin
instalado vas a ver **el conector dos veces** en `/mcp`: el de claude.ai y el del plugin. Los dos
apuntan al mismo servidor y a la misma cuenta, así que no se pierde ni se duplica ningún dato,
pero el asistente ve cada herramienta repetida.

Deja uno solo: en `/mcp` desactiva cualquiera de los dos (por ejemplo, el del plugin, si ya
tenías el otro conectado). Las skills siguen funcionando con el que quede.

## En claude.ai (web y celular)

En claude.ai el conector se agrega en la configuración de conectores con la URL
`https://api.musclememory.co/mcp`. Las skills de este repositorio también se pueden subir allí
una por una: comprime la carpeta de la skill (por ejemplo `plugins/muscle-memory/skills/guiar-sesion-entrenamiento/`)
en un `.zip` y súbela en la sección de skills de la configuración, si tu plan lo permite.

Guía completa: [musclememory.co/ayuda/claude](https://musclememory.co/ayuda/claude).

## Privacidad

- El plugin `muscle-memory` no corre ningún programa por su cuenta: son instrucciones y la dirección del conector.
  Tus datos van y vienen solo entre tu asistente y `api.musclememory.co`; el login es en
  `auth.musclememory.co`.
- La excepción es el tablero, y solo si lo pides: Claude crea en tu computador una carpeta con el
  código. Al levantarlo, Docker descarga la imagen de Python y las librerías de PyPI (versiones
  fijas), registra el tablero en `auth.musclememory.co` y lee tu analítica de
  `api.musclememory.co` en modo solo lectura. Queda en `localhost`, sin publicarse.
- Con OAuth, Claude recibe un token que solo sirve para el MCP de tu cuenta; puedes revocarlo
  cuando quieras.
- Tus datos de salud son privados frente a tu entrenador por defecto (privado con aviso), y
  la skill de privacidad te deja cambiarlo sin presiones.
- Lo que comes tampoco lo ve tu entrenador, salvo que le des ese permiso aparte.
- [Política de privacidad](https://musclememory.co/privacidad) ·
  [Términos](https://musclememory.co/terminos)

## Desarrollo

Estructura:

```text
.claude-plugin/marketplace.json   catálogo "laratech" con los dos plugins
plugins/muscle-memory/            el que va al directorio de Claude: solo texto, JSON e ícono
plugins/muscle-memory-tableros/   skill generar-tablero y su plantilla (Streamlit) con tests
scripts/validar.py                revisión de estructura que corre CI
```

En `plugins/muscle-memory/` no puede entrar código ni archivos de configuración de herramientas: el
directorio rechaza la versión. `scripts/validar.py` lo revisa.

Probarlo en local sin instalarlo:

```bash
claude --plugin-dir ./muscle-memory-plugin/plugins/muscle-memory
claude plugin validate ./muscle-memory-plugin/plugins/muscle-memory --strict --profile directory
```

Para publicar una versión nueva, sube `version` en el `.claude-plugin/plugin.json` de ese plugin: quien ya lo
tiene instalado se queda en su versión hasta que cambia ese campo.

CI (`.github/workflows/ci.yml`): estructura del plugin, ruff + pytest de la plantilla del
tablero y gitleaks.

## Licencia

MIT © Laratec SAS.
