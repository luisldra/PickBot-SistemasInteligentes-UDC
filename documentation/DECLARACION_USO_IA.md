# Declaración de uso de IA

**Proyecto Integrador · Sistemas Inteligentes 1 · Universidad de Caldas — 2026**
**Caso de uso:** PickBot — asistente de picking en bodega (Niveles 1, 2 y 3).

Este documento declara, de forma transparente, **cómo se usó la inteligencia artificial
generativa** durante el desarrollo del proyecto, en cumplimiento de los principios de
integridad académica de la asignatura.

---

## 1. Resumen

Usamos una herramienta de IA generativa (asistente de código tipo Claude) como **apoyo** en
dos frentes principales:

1. **Redacción de la documentación** del repositorio.
2. **Concretar y ordenar decisiones** de diseño que el equipo ya había discutido.

El **código** (Python del Nivel 2 y la planificación de rutas) y los **flujos** (el flujo de N8n del Nivel 1)
fueron **desarrollados por los integrantes del grupo**, usando la IA para **resolver dudas
puntuales y depurar errores** cuando surgían, no para producir el trabajo de forma autónoma.

> Cada integrante comprende y puede explicar el componente que implementó (RAG, agente
> LangChain, A\*, flujo N8n, web). Ningún fragmento se presenta sin haberse entendido.

---

## 2. En qué SÍ se usó la IA

- **Documentación:** redacción y estructura de los archivos `.md` del repositorio
  (READMEs por carpeta, `DESIGN.md`, `contenido_pptx.md`, `guiones.md`, esta misma
  declaración). El contenido técnico fue **revisado y validado** por el equipo para que
  refleje fielmente lo implementado.
- **Concretar decisiones:** ayudar a poner en palabras y justificar decisiones de diseño que
  el grupo ya había debatido (p. ej. por qué A\* y no BFS, por qué la heurística Manhattan es
  admisible, cuándo conviene RAG frente a un *lookup* estructurado, elección de Google Gemini
  como modelo común a los Niveles 1 y 2).
- **Resolución de dudas y depuración:** explicar mensajes de error, sugerir causas de *bugs*
  y proponer correcciones que luego el equipo **probó, entendió e integró** (por ejemplo:
  ajustes en el flujo de N8n, manejo de cuotas del modelo, configuración de credenciales,
  normalización de nombres de productos).

---

## 3. En qué NO se delegó a la IA

- El **diseño del caso de uso** (la bodega, el catálogo, las reglas operativas) y la
  **decisión de los niveles** fueron del equipo.
- La **implementación y prueba** del código y de los flujos la realizó el grupo: escribir y
  ejecutar el flujo de N8n, conectar credenciales (Gemini, Google Sheets, Gmail), montar la
  hoja de inventario/historial, correr el agente de LangChain y validar los resultados.
- La **comprensión** de cada componente: la IA no reemplaza el entendimiento; se usó como
  consultor, no como autor que se entrega sin revisar.

---

## 4. Trabajo realizado por el equipo

- **Nivel 2 + planificación de rutas (Python):** modelado del espacio de estados, A\* y BFS, métricas, el agente
  LangChain con RAG y herramientas, y la batería de pruebas con `pytest`.
- **Nivel 1 (N8n):** construcción del flujo visual (webhook → agente Gemini → catálogo en
  Google Sheets → historial → notificación por correo), conexión de credenciales y pruebas
  de extremo a extremo.
- **Web e integración:** la página estática que consume el *webhook*, y la verificación de que
  ambos niveles comparten el mismo caso de uso de forma coherente.

---

## 5. Verificabilidad

Cualquier afirmación de este repositorio es comprobable:

- Las **pruebas automáticas** (`python -m pytest -v`) validan la correctitud de la planificación de rutas y de
  las funciones puras del agente, sin necesidad de claves de API.
- Las **métricas** (A\* vs BFS, ruta optimizada vs naive) se regeneran con `benchmark.py` y
  `visualize.py`.
- En la **sustentación**, cada integrante puede explicar su parte y responder preguntas
  individuales sobre las decisiones tomadas.

---

> **Integrantes:** `<nombre 1>` — `<correo 1>` · `<nombre 2>` — `<correo 2>`
> **Herramienta de IA utilizada:** asistente de código (Claude).
> **Fecha:** junio de 2026.
