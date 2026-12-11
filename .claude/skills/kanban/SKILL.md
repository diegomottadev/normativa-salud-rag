---
name: kanban
description: Mantiene el tablero Kanban de Trello "normativa-salud-rag" sincronizado con el ciclo de cada tarea (propose → gate OK → apply → verify → commit) - crear la tarjeta, moverla en cada paso, tildar criterios, esperar a Diego o bloquear. Misma metodología que el tablero de SAM. Usar al abrir, avanzar o cerrar una tarea, cuando se pida "tablero", "kanban", "trello", "qué sigue" o el estado, y cuando aparezca una pregunta abierta o un bloqueo nuevo.
---

# Kanban de normativa-salud-rag (Trello)

- Tablero: https://trello.com/b/emMT9uv9
- IDs de tablero y listas: `.claude/trello.json`.
- Herramientas: MCP `trello` (`@delorenj/mcp-server-trello` 1.8.1, lanzado por `~/.local/bin/trello-mcp`;
  credenciales en `~/.config/trello-mcp/credentials`, que **nunca** se leen en voz alta, se copian ni se muestran).
  Si el MCP no está cargado en la sesión, decirlo y seguir trabajando; actualizar el tablero cuando vuelva.
- Metodología tomada del tablero de SAM, sin openspec.

## Lectura humana

Las tarjetas las tiene que poder leer alguien que **no programa**. La prueba: *"¿lo entendería alguien que no
programa y no conoce el código?"*. Si no, se reescribe.

- El cuerpo va en lenguaje natural: se nombran las cosas como se dicen ("la lista de normas", "si sigue vigente"),
  no como se llaman en el código (`corpus.yaml`, `derogada_por`).
- Lo técnico (archivos, campos, comandos, métricas crudas, roles) va **al final**, en el comentario
  "Observaciones técnicas", nunca en el título ni en la descripción.

## Una tarjeta = una tarea

- **Título:** lo que se va a notar, como un hecho. Ej.: "Cada norma queda dividida por artículo, lista para buscar".
- **Descripción**, en tres bloques en negrita:
  - **Qué pasa hoy:** …
  - **Qué se va a hacer:** …
  - **Cómo se va a notar:** …
- **Checklist `Criterios`:** una línea por criterio de aceptación, en lenguaje natural y verificable.
- **Checklist `Ciclo`:** propose · gate OK · apply · verify · commit.
- **Primer comentario "Observaciones técnicas":** archivos, campos, fuentes, dependencias, rol que la toma y
  sección del PRD (sin diffs).

## Columnas y límites (WIP)

| Lista | Momento de la tarea | Límite |
|---|---|---|
| Backlog | Analizada o propuesta, esperando el OK de Diego | — |
| Listo para empezar | Diego dio el OK (gate) | 3 |
| En curso | `apply` | **1** |
| Revisión | `verify` (tests, evaluación, code-review) | 2 |
| Esperando a Diego | Terminada; falta commit, o una decisión o prueba de Diego | — |
| Hecho | Diego confirmó el commit | — |
| Bloqueado | Pregunta sin respuesta que frena; el motivo va en un comentario | — |

## Reglas

1. **Antes de `apply`**: si "En curso" ya tiene una tarjeta, no empezar otra; avisar y proponer terminarla o bloquearla.
2. **Cada paso del ciclo** mueve la tarjeta y tilda el ítem de `Ciclo` en cuanto se cumplió y se verificó.
   Cada criterio se tilda cuando se comprobó, no cuando se escribió el código.
3. **Al terminar**: mover a "Esperando a Diego" con el comentario de cierre (formato abajo).
4. **Cuando Diego confirma el commit**: verificar en lectura (`git log -1`), comentar el hash, comentar el
   "✅ Hecho" y mover a "Hecho".
5. **Bloqueos y preguntas abiertas**: mover a "Bloqueado" con comentario (qué falta, quién lo resuelve). Un hallazgo
   fuera de alcance es una tarjeta nueva en Backlog, no trabajo dentro de la tarjeta actual.
6. La fuente de verdad es el repo (`docs/PRD.md` y el código); si el tablero no coincide, se corrige el tablero.

## Formato de los comentarios

**Cierre** (al pasar a "Esperando a Diego"):

```
Cerrado (DD/MM/AAAA). Esperando a Diego: commit.

**Qué hace:** 2–4 líneas en lenguaje natural.

**Verificación:** tests (pasan/fallan), métricas medidas, code-review.

**Commit (sugerido):**
`tipo(ámbito): descripción`

**Archivos a incluir:**
- …
NO incluir .env ni data/raw si no corresponde.
```

**Commit hecho:** `Commit <hash> en main (DD/MM/AAAA).`

**Hecho** (al mover a "Hecho"):

```
✅ Hecho (DD/MM/AAAA, por indicación de Diego).

**Aporte:** qué gana el proyecto con esto, en lenguaje natural, con los números que lo respaldan
(ej. Recall@5 antes y después).
```

## Qué va a Trello y qué no

Sí: título, estado, criterios en lenguaje natural, archivos tocados, tests y métricas, descripción de commit, hash.
**Nunca**: tokens ni claves, valores del `.env`, el nombre de la empresa, diffs.

## "qué sigue" / estado

Leer el tablero y responder: qué está en curso, qué espera a Diego, qué está bloqueado y cuál es la próxima
tarjeta de "Listo para empezar". No mover nada.
