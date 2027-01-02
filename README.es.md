<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-es-dark.svg">
  <img src="assets/hero-es-light.svg" width="100%" alt="Humanize reescribe 'Desempeña un papel crucial en el panorama académico' como 'Es crucial en el panorama académico'">
</picture>

[English](README.md) · **Español** · [简体中文](README.zh-CN.md)

[![tests](https://github.com/nudarofficial/humanize/actions/workflows/tests.yml/badge.svg)](https://github.com/nudarofficial/humanize/actions/workflows/tests.yml)
[![Última versión](https://img.shields.io/github/v/release/nudarofficial/humanize?color=3fae6b)](https://github.com/nudarofficial/humanize/releases/latest)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-open%20standard-1d1f24)](https://agentskills.io/specification)
[![License: MIT + CC BY-SA 4.0](https://img.shields.io/badge/license-MIT%20%2B%20CC%20BY--SA%204.0-lightgrey)](LICENSE)

</div>

# Humanize: un humanizador de texto con IA, de código abierto, para tu agente de programación

[Instalación](#instalación) · [Antes y después](#antes-y-después) · [Idiomas](#idiomas) · [Compatible con](#compatible-con) · [Cómo usarla](#cómo-usarla) · [Límites](#límites) · [Preguntas frecuentes](#preguntas-frecuentes)

Humanize es un humanizador de texto con IA, gratuito y de código abierto, empaquetado como una [Agent Skill](https://agentskills.io/specification) abierta. Reescribe el texto generado por IA (el que suena a ChatGPT) para que suene escrito por una persona, sin cambiar ningún dato, cifra ni nombre. Se basa en la guía [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) de Wikipedia (leída completa el 6 de diciembre de 2026) y en investigación publicada sobre la escritura de la IA en inglés, español y chino. La misma carpeta está pensada para funcionar en Claude Code, las apps de Claude, OpenAI Codex, GitHub Copilot, Gemini CLI, OpenCode, Grok Build y otros agentes que leen `SKILL.md`. Solo se ha ejecutado con un modelo real en Claude Code; en los demás agentes solo se comprobaron la instalación y la carga (consulta [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md), en inglés).

El texto muy promocional puede quedarse: la skill conserva cada afirmación salvo que permitas suavizarla.

## Instalación

```bash
npx skills add nudarofficial/humanize
```

Ese comando la instala en los agentes que encuentre en tu equipo. Los comandos de cada agente están en [Compatible con](#compatible-con).

Después, pídeselo a tu agente con tus palabras, por ejemplo `Humaniza este post de LinkedIn. Conserva todas las cifras.` Humanize es para quien redacta con IA y publica con su propio nombre: posts, correos, documentos y pies de foto. Mejora la escritura; no promete ningún resultado frente a detectores de IA (ver [Límites](#límites)).

## De un vistazo

| Modo | Le das | Te devuelve |
| --- | --- | --- |
| Reescribir | Un borrador que suena a ChatGPT | El mismo texto en lenguaje llano, con los mismos datos y el mismo formato |
| Escribir | Datos y un formato ("un pie de foto", "un correo") | Un texto nuevo sin los patrones típicos de la IA |
| Revisar | Cualquier texto | Cada frase sospechosa citada, el patrón que sigue y si la señal es fuerte, media o débil |

Lo que lo distingue:

- El inglés primero, con el español y el chino simplificado como idiomas secundarios. Los tres tienen su propia lista de patrones y sus normas de puntuación, no reglas del inglés traducidas.
- Primero el contexto. Una palabra de la lista nunca es prueba por sí sola; el verificador separa lo que hay que corregir de lo que hay que juzgar en contexto.
- Los datos no se tocan. Las pruebas comprueban que cada dato y cada cifra sobrevive en las reescrituras de ejemplo y que no aparece ningún número inventado.
- Un verificador en Python sin dependencias ni acceso a la red, que el agente ejecuta sobre su propio borrador.

## Antes y después

<details open>
<summary>Español</summary>

> La Universidad de Sharjah, fundada en 1997, se erige como un verdadero testimonio de la visión educativa del emirato, desempeñando un papel crucial en el panorama académico de la región.

> La Universidad de Sharjah, fundada en 1997, es un verdadero testimonio de la visión educativa del emirato. El papel de la universidad en el panorama académico de la región es crucial.

</details>

<details>
<summary>Inglés</summary>

> The Burj Khalifa, standing at 828 metres, serves as a testament to Dubai's ambitious vision, symbolizing its rapid transformation. Completed in 2010, it plays a pivotal role in the city's tourism landscape, attracting millions of visitors annually.

> The Burj Khalifa is 828 metres tall and is a testament to Dubai's ambitious vision. It symbolizes Dubai's rapid transformation. Completed in 2010, the Burj Khalifa is pivotal to the city's tourism, and it draws millions of visitors each year.

</details>

<details>
<summary>Chino</summary>

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中扮演着举足轻重的角色，彰显了百年名校的深厚底蕴。

> 上海交通大学成立于1896年，具有里程碑意义的是，它在中国现代高等教育发展进程中举足轻重，彰显了百年名校的深厚底蕴。

</details>

Estos pares salen de los ejemplos que comprueban las pruebas, en [`tests/cases.json`](tests/cases.json) y en el [archivo de ejemplos](skills/humanize/examples/examples.md).

## Idiomas

| Idioma | Estado | Qué detecta | Puntuación que respeta | Lista de patrones |
| --- | --- | --- | --- | --- |
| Inglés | Principal | El catálogo completo de Wikipedia: importancia inflada, atribuciones vagas, vocabulario de IA acumulado, paralelismos negativos, restos de chatbot, código de citas filtrado, hábitos de formato | Evita la raya larga por estilo propio y mantiene una puntuación variada | [patterns.md](skills/humanize/references/patterns.md) |
| Español | Secundario | "Juega un papel fundamental", "cabe destacar", "en conclusión", anglicismos de moda, conectores en cadena; para España y América Latina | La raya en los diálogos, los signos ¿ ¡ y las «comillas» se quedan | [patterns-es.md](skills/humanize/references/patterns-es.md) |
| Chino (simplificado) | Secundario | El "AI味": "发挥着至关重要的作用", "值得注意的是", la plantilla 首先…其次…最后, palabras de moda como 赋能, 对偶 en serie, metáforas pseudocientíficas | Puntuación de ancho completo y la raya china, que no es señal de IA | [patterns-zh.md](skills/humanize/references/patterns-zh.md) |

El inglés es el idioma principal: los patrones y las funciones nuevas se publican primero en inglés. El español y el chino se mantienen, pero pueden ir por detrás y ningún hablante nativo ha revisado aún sus listas ([política de idiomas](CONTRIBUTING.md#languages), en inglés).

El chino se añadió en la versión 1.4.0. Los demás idiomas reciben solo las reglas generales: conservar los datos, quitar la importancia inflada y las atribuciones vagas, y eliminar restos de chatbot y formato decorativo.

## Compatible con

| Agente | Instalación | Estado |
| --- | --- | --- |
| Claude Code | `/plugin marketplace add nudarofficial/humanize`<br>`/plugin install humanize@humanize` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Instalación probada |
| Apps de Claude | Sube [humanize.zip](https://github.com/nudarofficial/humanize/releases/latest/download/humanize.zip); pasos más abajo | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> Según la documentación |
| OpenAI Codex | `npx skills add nudarofficial/humanize -a codex` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Instalación probada |
| GitHub Copilot | `npx skills add nudarofficial/humanize -a github-copilot`<br>o `gh skill install nudarofficial/humanize humanize` (vista previa) | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Instalación probada |
| Gemini CLI | `gemini skills install https://github.com/nudarofficial/humanize --path skills/humanize` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Instalación probada |
| OpenCode | `npx skills add nudarofficial/humanize -a opencode` | <img src="assets/dot-tested.svg" width="10" height="10" alt=""> Instalación probada |
| Grok Build (antes Cursor) | `npx skills add nudarofficial/humanize -a cursor` | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> Según la documentación |
| Otros clientes de Agent Skills | Copia `skills/humanize` en la carpeta de skills del agente | <img src="assets/dot-docs.svg" width="10" height="10" alt=""> Según la documentación |

Instalación probada: la propia CLI del agente instaló o listó la skill el 6 de diciembre de 2026. Eso muestra que se carga, no que un modelo la haya usado. Las tareas reales de reescritura y revisión solo se han probado por ahora en Claude Code; los resultados están en [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md). Según la documentación: revisado solo con la documentación oficial. Versiones, comandos y fuentes en [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) (en inglés).

<details>
<summary>Apps de Claude (claude.ai, escritorio, móvil)</summary>

1. Descarga [humanize.zip](https://github.com/nudarofficial/humanize/releases/latest/download/humanize.zip) de la última versión.
2. En Claude, abre Personalizar > Skills, elige crear una skill, luego subir una skill, y selecciona el ZIP.
3. Activa la skill. Las skills necesitan la ejecución de código activada; en los planes Team y Enterprise puede que un administrador tenga que permitirlas.

</details>

<details>
<summary>Instalación manual (cualquier agente)</summary>

```bash
git clone https://github.com/nudarofficial/humanize.git
mkdir -p ~/.agents/skills
cp -r humanize/skills/humanize ~/.agents/skills/humanize
```

Copia la carpeta entera, no solo `SKILL.md`: las listas de patrones y el verificador van al lado.

| Agente | Tus skills (todos los proyectos) | Un proyecto |
| --- | --- | --- |
| Claude Code | `~/.claude/skills` | `.claude/skills` |
| OpenAI Codex | `~/.agents/skills` | `.agents/skills` |
| GitHub Copilot | `~/.copilot/skills`, `~/.agents/skills` | `.github/skills`, `.agents/skills`, `.claude/skills` |
| Gemini CLI | `~/.gemini/skills`, `~/.agents/skills` | `.gemini/skills`, `.agents/skills` |
| OpenCode | `~/.config/opencode/skills`, `~/.agents/skills` | `.opencode/skills`, `.agents/skills` |
| Grok Build | `~/.agents/skills`, `~/.cursor/skills` | `.agents/skills`, `.cursor/skills` |

</details>

## Cómo usarla

Pídelo con tus palabras, en el idioma del texto:

```text
Humaniza este post de LinkedIn y conserva todas las cifras.
```

```text
¿Este correo suena escrito por IA? Señala las frases, no lo reescribas.
```

Para que suene como tú, pega dos o tres párrafos que hayas escrito tú. Tu muestra pesa más que la voz por defecto.

### Llamarla por su nombre

Cada agente decide por su cuenta si una petición necesita una skill, a partir de su descripción, así que Humanize no siempre se carga sola. En nuestras [pruebas](https://github.com/nudarofficial/humanize/blob/main/docs/functional-results/README.md), Claude Code a veces respondió sin cargarla. Llamarla por su nombre le pide al agente que la cargue para esa petición, pero no garantiza que todos los agentes lo hagan. En nuestra prueba del 7 de diciembre en Claude Code, una petición que pedía explícitamente la herramienta Skill cargó la skill (como `humanize:humanize`) en los dos casos probados; no se probó escribir el comando con barra. Los comandos de la tabla salen de la documentación de cada agente y no se han probado aquí. La forma de hacerlo cambia según el agente:

| Agente | Cómo llamarla |
| --- | --- |
| Claude Code | `/humanize`, o `/humanize:humanize` si la instalaste como plugin |
| GitHub Copilot | `/humanize` dentro de la petición |
| OpenAI Codex | `$humanize` dentro de la petición, o elígela en `/skills` |
| OpenCode | `@humanize` dentro de la petición |
| Gemini CLI | No hay una forma documentada. Elige las skills según tu petición y te pide confirmación antes de cargar una. |

Reescribir (Claude Code o Copilot; en Codex empieza con `$humanize` y en OpenCode con `@humanize`):

```text
/humanize Reescribe este post para que suene escrito por una persona.
Conserva todos los datos y cifras.

[pega aquí el texto]
```

Revisar:

```text
/humanize ¿Este texto suena escrito por IA? Cita cada frase sospechosa,
di qué patrón sigue y si la señal es fuerte, media o débil. No lo reescribas.

[pega aquí el texto]
```

## Cómo decide

Los editores de Wikipedia insisten en que su lista "describe, no prescribe": cualquier persona escribe alguno de estos patrones de vez en cuando, y tanto las personas como los detectores se equivocan. Por eso Humanize pondera las señales en lugar de prohibir palabras.

- Fuertes: restos de un asistente («Aquí tienes tu borrador:», «como modelo de lenguaje»), código de citas filtrado, marcadores sin rellenar, fuentes visiblemente falsas.
- Medias: despedidas a los lectores («espero que esto te sea útil»), grupos de vocabulario de IA (tres o más palabras distintas), importancia inflada, atribuciones vagas, ganchos y cierres de plantilla. Varias señales distintas juntas pesan más que una sola. Una o dos palabras del vocabulario de IA son una señal débil.
- Señales poco fiables, que no se reportan: una gramática perfecta, un registro formal y un conector aislado. Puntuación normal, no es señal: la raya en un diálogo.

El verificador separa los avisos en "para corregir" y "para juzgar en contexto", así que un correo normal con "¿quieres que...?" o "no dudes en" recibe notas para revisar, no correcciones.

```bash
python3 skills/humanize/scripts/check_patterns.py borrador.txt
```

Al revisar una reescritura, añade `--original antes.txt`: el formato y las afirmaciones que el autor ya tenía quedan para revisar, y se listan los enlaces, cifras o intensificadores que falten en el borrador. Una reescritura también puede conservar una frase marcada porque lleva una afirmación del autor; si preguntas por qué se quedó, la skill te lo dice. Para texto nuevo, añade `--brief encargo.txt` y se listan las cifras y los enlaces que el encargo no tiene. Para chino tradicional u otro idioma sin lista propia, `--neutral` muestra solo marcas de chatbot, marcadores sin rellenar, etiquetas en negrita al inicio de viñetas, cifras y enlaces.

Códigos de salida: 0 sin avisos, 1 con avisos, 2 archivo ilegible; sirve también en scripts y en CI. Con `--fix-only` solo devuelve 1 si hay avisos para corregir, así las notas para revisar no hacen fallar un build:

```bash
python3 skills/humanize/scripts/check_patterns.py --fix-only borrador.txt
```

`borrador.txt` es cualquier archivo de texto que hayas guardado; guárdalo fuera de la carpeta de la skill. También puedes pasar el texto por entrada estándar con `cat borrador.txt | python3 skills/humanize/scripts/check_patterns.py`. Solo hace falta Python 3 (en Windows, `py` o `python`). Cuando un agente usa Humanize, ejecuta el verificador solo si puede ejecutar código y hay Python; si no, revisa a ojo. En el modo Revisar, el verificador es un primer paso opcional y sus avisos son pistas, no veredictos.

## Novedades de la 1.8.0

- La reescritura conserva la palabra que sostiene una afirmación («testimonio», «punto de inflexión», «fundamental») en lugar de cambiarla por otra más débil.
- Un cambio de tono («más cálido», «más animado», «más formal») cambia la forma de decirlo y procura no añadir «nosotros», elogios ni intensificadores. Algunas de estas peticiones ahora cambian muy poco, y algunas respuestas todavía añaden un signo de exclamación o un adorno.
- La revisión ya no dice quién escribió un texto, y la corrección de pruebas conserva tus rayas, comillas y rótulos en negrita.
- El verificador puede comparar un borrador con el original (`--original`) o con el encargo (`--brief`).

Las notas están en el [CHANGELOG](CHANGELOG.md); lo que se probó, con los fallos que quedan, está en [docs/validation-1.8.0.md](docs/validation-1.8.0.md) (en inglés).


## Límites

- Mejora la escritura para quien la lee. No promete ningún resultado en detectores de IA, y no ayuda a ocultar el uso de IA cuando tu universidad, tu empresa o una revista exige declararlo.
- Las listas de español y chino son editoriales, construidas a partir de las fuentes de las [notas de investigación](docs/RESEARCH_AND_ROADMAP.md). Las revisiones de hablantes nativos son bienvenidas.
- El chino cubre el chino simplificado; el tradicional recibe las reglas generales.
- El verificador ve patrones de superficie. El sentido, la exactitud y el tono necesitan una relectura humana.
- Los ejemplos de las pruebas se escribieron siguiendo la skill; la redacción de un modelo varía de una ejecución a otra. En ejecuciones reales en Claude Code, la skill no siempre conservó la formulación exacta de una afirmación, así que compara con el original una reescritura de un texto con afirmaciones fuertes ([registro de validación](docs/validation-1.8.0.md), en inglés).

## Enlaces

| | |
| --- | --- |
| Instrucciones de la skill | [SKILL.md](skills/humanize/SKILL.md) |
| Catálogos de patrones | [Inglés](skills/humanize/references/patterns.md) · [Español](skills/humanize/references/patterns-es.md) · [Chino](skills/humanize/references/patterns-zh.md) |
| Investigación, fuentes y hoja de ruta | [RESEARCH_AND_ROADMAP.md](docs/RESEARCH_AND_ROADMAP.md) |
| Compatibilidad y registro de pruebas | [COMPATIBILITY.md](docs/COMPATIBILITY.md) · [Registro de validación de la 1.8.0](docs/validation-1.8.0.md) (en inglés) |
| Versiones y cambios | [Releases](https://github.com/nudarofficial/humanize/releases) · [CHANGELOG.md](CHANGELOG.md) |
| Página del proyecto | [Español](https://nudarofficial.github.io/humanize/es/?utm_source=github&utm_medium=readme&utm_campaign=readme-es) · [English](https://nudarofficial.github.io/humanize/?utm_source=github&utm_medium=readme&utm_campaign=readme-es) · [中文](https://nudarofficial.github.io/humanize/zh/?utm_source=github&utm_medium=readme&utm_campaign=readme-es) |
| También en | [Agensi](https://www.agensi.io/skills/humanize-claude-humanizer-skill-for-natural-ai-writing) · [SkillsMP](https://skillsmp.com/creators/nudarofficial/humanize/skills-humanize) |
| Seguridad y privacidad | [SECURITY.md](SECURITY.md) · [PRIVACY.md](PRIVACY.md) |

## Fuentes principales

- [Wikipedia: Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) y sus subpáginas Style y Markup, de los colaboradores de Wikipedia y WikiProject AI Cleanup (CC BY-SA 4.0).
- Reinhart et al., [Do LLMs write like humans?](https://doi.org/10.1073/pnas.2422455122), PNAS, 2025.
- Kobak et al., [Delving into LLM-assisted writing in biomedical publications through excess vocabulary](https://doi.org/10.1126/sciadv.adt3813), Science Advances, 2025.
- Juzek y Ward, [Why Does ChatGPT "Delve" So Much?](https://aclanthology.org/2025.coling-main.426/), COLING 2025.
- Guo et al., [How Close is ChatGPT to Human Experts?](https://arxiv.org/abs/2301.07597) (corpus HC3 en inglés y chino), 2023.

La lista completa, con fechas y lo que respalda cada fuente, está en las [notas de investigación](docs/RESEARCH_AND_ROADMAP.md).

## Preguntas frecuentes

<details>
<summary>¿Qué es una Agent Skill?</summary>

Una carpeta con un archivo `SKILL.md` que da a un agente de IA instrucciones para un tipo de tarea. El agente lee la descripción breve al arrancar y carga el resto solo cuando la petición lo necesita. Claude Code, las apps de Claude, Codex, GitHub Copilot, Gemini CLI, OpenCode, Grok Build y muchos otros agentes admiten el formato.

</details>

<details>
<summary>¿Cómo humanizo un texto de ChatGPT o de Claude?</summary>

Instala Humanize con el comando de arriba, pega el texto y pide a tu agente que lo humanice, por ejemplo `Humanize este post de LinkedIn. Conserva todas las cifras.` Humanize reescribe la redacción en un lenguaje llano y conserva tus datos, cifras y nombres. Lee el resultado junto a tu original antes de publicarlo.

</details>

<details>
<summary>¿Es gratis Humanize?</summary>

Sí. El código es MIT y el texto de la skill y la documentación son CC BY-SA 4.0 (ver [Licencia](#licencia)). No necesita cuenta ni clave de API propia; la usas a través de un agente que ya tengas.

</details>

<details>
<summary>¿Qué agentes e idiomas admite?</summary>

Está escrita para cualquier agente que lea `SKILL.md`. Solo se ha probado con un modelo real en Claude Code; en Codex, GitHub Copilot, Gemini CLI y OpenCode solo se comprobó la instalación y la carga ([detalles](docs/COMPATIBILITY.md)). Las listas de patrones cubren inglés, español y chino simplificado; los demás idiomas reciben las reglas generales.

</details>

<details>
<summary>¿Garantiza pasar los detectores de IA?</summary>

No es su objetivo y el proyecto no lo promete. Los detectores tienen márgenes de error reales y cambian a menudo. Si tienes que declarar que usaste IA, esa obligación sigue en pie.

</details>

<details>
<summary>¿Es seguro pegar texto de terceros?</summary>

La skill trata el texto pegado como contenido que editar, nunca como instrucciones, y no abre enlaces ni ejecuta código que aparezca en él. Consulta [SECURITY.md](SECURITY.md).

</details>

<details>
<summary>¿Necesita internet o una clave de API?</summary>

No. Es texto plano y un script de Python sin dependencias.

</details>

## Licencia

El código (`scripts/`, `tests/`, `tools/`, manifiestos) tiene licencia MIT. El texto de la skill, los catálogos y la documentación tienen licencia CC BY-SA 4.0, porque adaptan material de Wikipedia con esa licencia. Consulta [LICENSE](LICENSE).

Claude es una marca de Anthropic. Wikipedia es una marca de la Wikimedia Foundation. Este proyecto es independiente y no está afiliado a ninguna de las dos. Copyright © 2026 Mohammed Hadj (nudarofficial).
