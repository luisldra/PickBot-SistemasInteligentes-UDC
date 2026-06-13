# Documentación de PickBot

Esta carpeta reúne los documentos de apoyo para la **entrega, la presentación y la
sustentación** del proyecto. No contiene código: son los materiales que conectan el trabajo
técnico con lo que pide la rúbrica.

> Volver al [README raíz](../README.md). Para lo técnico, ver
> [Nivel 1 (N8n)](../workflow/README.md), [Niveles 2/3 (notebook)](../notebook/README.md) y
> [datos / base de conocimiento](../data/README.md).

---

## Índice de documentos

### [`DESIGN.md`](DESIGN.md) — Diseño y justificación técnica
Explica el **por qué** de cada decisión: la coherencia entre los tres niveles, el modelado
del espacio de estados, la elección de A\*, la demostración de que la heurística Manhattan es
**admisible y consistente**, las métricas instrumentadas, el alcance honesto del problema
multi-parada (TSP con nearest-neighbor), y una tabla de **trazabilidad con la rúbrica** más
los riesgos conocidos y sus mitigaciones.

**Cuándo usarlo:** para estudiar antes de la **sustentación / Q&A individual**, para redactar
la sección de justificación de las diapositivas y para entender cómo encaja cada módulo de
`src/`. Es el documento de referencia técnica más completo.

### [`contenido_pptx.md`](contenido_pptx.md) — Texto para las 12 diapositivas
Contiene el **contenido listo para copiar** en cada una de las 12 diapositivas de la
plantilla oficial: portada, justificación, introducción, los bloques de N8n (Nivel 1),
los de LangChain (Nivel 2), los de la técnica A\* (Nivel 3, con las tablas de métricas) y las
conclusiones. Incluye los espacios `<...>` que debes reemplazar con tus datos (integrantes,
enlaces de video, capturas).

**Cuándo usarlo:** al **armar el PPTX**. Copia cada bloque en su diapositiva y completa todos
los placeholders (la rúbrica penaliza dejar texto gris sin reemplazar).

### [`guiones.md`](guiones.md) — Guiones de video y sustentación
Reúne cuatro cosas: (A) guion del **video de N8n** (Nivel 1, 3–8 min), (B) guion del **video
de LangChain** (Niveles 2 y 3, 4–10 min), (C) plan de la **sustentación en vivo** con reparto
por integrante y un banco de **preguntas probables del docente con respuestas clave**, y
(D) una **checklist de entrega** para no perder puntos.

**Cuándo usarlo:** al **grabar los videos**, al **repartir y ensayar la sustentación**, y
como **verificación final** antes de entregar (la checklist de la sección D).

### [`DECLARACION_USO_IA.md`](DECLARACION_USO_IA.md) — Declaración de uso de IA
Declara de forma transparente **cómo se usó la IA generativa**: para redactar la documentación
y concretar decisiones, mientras que el **código y los flujos los desarrolló el equipo**,
apoyándose en la IA solo para resolver dudas y depurar errores. Cumple los principios de
integridad académica de la asignatura.

**Cuándo usarlo:** inclúyelo en la **entrega** y tenlo a mano en la **sustentación** por si
preguntan sobre el uso de IA.

---

## Orden sugerido de uso

1. Lee [`DESIGN.md`](DESIGN.md) para dominar el contenido técnico.
2. Arma el PPTX con [`contenido_pptx.md`](contenido_pptx.md).
3. Graba los videos y prepara la sustentación con [`guiones.md`](guiones.md).
4. Antes de entregar, recorre la **checklist** de la sección D de `guiones.md`.
