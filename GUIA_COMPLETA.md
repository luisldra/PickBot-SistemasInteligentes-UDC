# Guía completa de PickBot — explicada paso a paso

> **Para quién es este documento:** para cualquier persona, tenga o no formación técnica.
> Aquí se explica **qué** es el proyecto, **por qué** se tomó cada decisión, **qué se espera
> mostrar** en la evaluación, **hasta dónde llega** (alcance) y **cómo hacer cambios** si se
> necesita. Si solo vas a leer un archivo del proyecto, lee este.

> **Documentos relacionados (más técnicos):** [README.md](README.md) (resumen y comandos),
> [docs/DESIGN.md](docs/DESIGN.md) (justificación técnica), [docs/contenido_pptx.md](docs/contenido_pptx.md)
> (texto de las diapositivas), [docs/guiones.md](docs/guiones.md) (guion de videos y sustentación).

---

## Índice
1. [En una frase: ¿qué es esto?](#1-en-una-frase-qué-es-esto)
2. [El encargo: qué pidió el profesor](#2-el-encargo-qué-pidió-el-profesor)
3. [Nuestra respuesta: el caso de uso "PickBot"](#3-nuestra-respuesta-el-caso-de-uso-pickbot)
4. [Alcance: qué hace y qué NO hace el proyecto](#4-alcance-qué-hace-y-qué-no-hace-el-proyecto)
5. [Glosario sin tecnicismos](#5-glosario-sin-tecnicismos)
6. [Las tres etapas, decisión por decisión](#6-las-tres-etapas-decisión-por-decisión)
7. [Mapa del proyecto: qué hay en cada carpeta](#7-mapa-del-proyecto-qué-hay-en-cada-carpeta)
8. [Cómo poner todo a funcionar (paso a paso)](#8-cómo-poner-todo-a-funcionar-paso-a-paso)
9. [Qué se espera mostrar en la evaluación](#9-qué-se-espera-mostrar-en-la-evaluación)
10. [Recetas para hacer cambios comunes](#10-recetas-para-hacer-cambios-comunes)
11. [Cómo sabemos que funciona (calidad y pruebas)](#11-cómo-sabemos-que-funciona-calidad-y-pruebas)
12. [Lo que falta por hacer (tareas humanas)](#12-lo-que-falta-por-hacer-tareas-humanas)

---

## 1. En una frase: ¿qué es esto?

**PickBot** es un asistente para una **bodega** (almacén) que hace dos cosas:
1. **Responde preguntas** sobre los productos y las reglas del almacén (dónde está cada cosa,
   horarios, qué productos son frágiles, etc.).
2. **Calcula la ruta más corta** para que un operario recoja los productos de un pedido,
   caminando por los pasillos sin chocar con las estanterías.

Lo construimos de **tres formas distintas y cada vez más avanzadas**, porque así lo pide la
materia. Es el mismo asistente, mostrado con tres tecnologías.

---

## 2. El encargo: qué pidió el profesor

El trabajo final de **Sistemas Inteligentes 1** (Universidad de Caldas) se evalúa por
**niveles que suman nota**, sobre **un mismo caso de uso** elegido por el grupo:

| Nivel | Qué hay que entregar | Cuánto vale | Nota máxima acumulada |
|---|---|---|---|
| **1 (obligatorio)** | Un flujo de automatización en **N8n** + video + archivo JSON | 0.0 a 3.5 | 3.5 |
| **2 (opcional)** | El mismo caso programado en **LangChain** (Python) + video | hasta +1.0 | 4.5 |
| **3 (opcional)** | Una **técnica del curso** (búsqueda, juegos, aprendizaje, etc.) integrada | hasta +0.5 | 5.0 |

Además se entrega una **plantilla PowerPoint de 12 diapositivas** y un **repositorio de
código** (esto que estás viendo). En la sustentación hay 10 min de exposición, 5 de demo en
vivo y 5 de preguntas **individuales** (cada integrante debe saber explicar su parte).

**Nuestra meta:** llegar a **5.0**, es decir, hacer los tres niveles.

> La regla oficial completa está en el documento del profesor (`Fwd Trabajo Final.../propuesta_evaluacion_SI1_UCaldas.docx`).

---

## 3. Nuestra respuesta: el caso de uso "PickBot"

Elegimos una **bodega de logística** porque permite mostrar de forma natural las dos cosas
que valora el curso: **conversar con IA** (responder sobre el catálogo) y **razonar/buscar**
(encontrar la mejor ruta).

**¿Por qué esta idea y no otra?**
- Es **concreta y realista**: las bodegas existen y el problema (perder tiempo buscando y
  caminando de más) es real.
- Permite usar **A\***, un algoritmo clásico del curso, de forma que **encaje de verdad** con
  la parte de IA conversacional, no como un añadido artificial.
- Es **fácil de demostrar en vivo**: se pide un pedido y se ve la ruta dibujada.

**La historia que contamos:** un operario le escribe a PickBot "arma un pedido con un monitor,
una copa de vidrio y leche". PickBot entiende el mensaje, busca dónde está cada producto y
**calcula el recorrido más corto** desde la entrada hasta la zona de empaque.

---

## 4. Alcance: qué hace y qué NO hace el proyecto

Ser claros con el alcance es parte de la nota (evita "prometer de más").

**✅ Lo que SÍ hace:**
- Responde preguntas sobre un catálogo de 12 productos y las políticas de la bodega (RAG).
- Calcula la ruta óptima **entre dos puntos** evitando estanterías (algoritmo A\*).
- Para un pedido de varios productos, decide un **buen orden** de visita y une los tramos.
- Mide y compara: cuántos pasos, cuántos nodos explora, cuánto tarda, y cuánto mejora frente
  a no optimizar.
- Funciona de tres maneras: flujo visual (N8n), código (LangChain) y como servicio web (API).

**❌ Lo que NO hace (y por qué):**
- **No garantiza el orden perfecto** cuando hay muchos productos. Encontrar el orden
  matemáticamente óptimo de muchas paradas es el "problema del viajante" (TSP), que es muy
  costoso. Usamos una buena aproximación (vecino más cercano) y lo decimos honestamente. La
  mejora futura propuesta es usar una *metaheurística* para esto.
- **No usa una bodega real con sensores**: trabajamos con un plano simulado (una cuadrícula),
  que es la abstracción estándar y suficiente para demostrar la técnica.
- **No reentrena modelos de IA**: usamos un modelo de lenguaje ya existente (de OpenAI).

---

## 5. Glosario sin tecnicismos

- **IA conversacional / LLM (modelo de lenguaje):** un programa que entiende y genera texto,
  como ChatGPT. Aquí lo usamos para entender lo que pide el operario.
- **RAG (Recuperación Aumentada por Generación):** técnica para que la IA responda **con base
  en nuestros documentos** (el catálogo), en lugar de inventar. Primero *busca* el fragmento
  relevante y luego *responde* usándolo. Como un estudiante que consulta el apunte antes de
  contestar.
- **Agente:** una IA que no solo habla, sino que **usa herramientas** (por ejemplo, llamar a
  la calculadora de rutas) para resolver lo que se le pide.
- **Herramienta (Tool):** una función que el agente puede "invocar". Aquí tenemos dos:
  "buscar en el catálogo" y "planificar la ruta".
- **A\* (a-estrella):** un algoritmo clásico para encontrar el **camino más corto** en un mapa.
  Es "inteligente" porque se guía con una **pista (heurística)** hacia el destino, así no
  explora de más.
- **Heurística:** una estimación de "qué tan lejos estoy del objetivo". Aquí usamos la
  **distancia Manhattan** (contar cuadras en horizontal + vertical, como en una ciudad).
- **N8n:** una herramienta para crear automatizaciones **arrastrando bloques** (nodos), sin
  programar línea por línea.
- **LangChain:** una librería de Python para construir aplicaciones de IA **con código**.
- **Nodo / celda / grid:** el plano de la bodega se divide en cuadritos (celdas). Cada cuadrito
  por el que se puede caminar es un "nodo" del mapa.

---

## 6. Las tres etapas, decisión por decisión

### Etapa / Nivel 1 — Automatización visual con N8n
**Qué mostramos:** un flujo donde, sin escribir casi código, un chat recibe la pregunta, una
IA la responde consultando el catálogo, recuerda la conversación y puede pedir la ruta.

**Decisiones y porqués:**
- **Usamos el patrón que enseñó el profesor** (chat → Agente IA → memoria → base de
  conocimiento). Decisión segura: va alineado con lo evaluado.
- **Memoria en Postgres** y **base de conocimiento en Supabase**: son los bloques estándar de
  N8n para "recordar" y para "buscar en documentos".
- **Una herramienta HTTP** que llama a nuestra calculadora de rutas (la del Nivel 3). Así,
  incluso el flujo visual puede planificar recorridos.

**Archivo:** [workflow/pickbot_n8n.json](workflow/pickbot_n8n.json) (se importa en N8n).
Explicación detallada en [workflow/README.md](workflow/README.md).

### Etapa / Nivel 2 — El mismo asistente, ahora en código (LangChain)
**Qué mostramos:** el mismo comportamiento del Nivel 1, pero programado, lo que da **control
total** y permite **pruebas automáticas**.

**Decisiones y porqués:**
- **Temperatura 0** en el modelo: queremos respuestas **precisas y repetibles** (una bodega no
  necesita creatividad, necesita exactitud).
- **RAG con FAISS** (una base de búsqueda que corre en el propio computador): es **gratis y
  reproducible**, ideal para el notebook y la demo.
- **Dos herramientas**: "buscar_producto" (consulta el catálogo) y "planificar_ruta" (calcula
  el recorrido). La de rutas es **Python puro**: funciona aunque no haya clave de IA, lo que
  permite probar y demostrar el Nivel 3 sin depender de internet.
- **Razonamiento ReAct**: el agente "piensa en voz alta" qué herramienta necesita antes de
  actuar. Esto es lo que se ve con `verbose=True` y sirve para explicar la "cadena de
  pensamiento" que pide la rúbrica.

**Archivos:** [src/agent.py](src/agent.py) (el agente), [notebook/PickBot.ipynb](notebook/PickBot.ipynb)
(la demostración celda por celda), [src/api.py](src/api.py) (lo publica como servicio web).
Más detalle en [src/README.md](src/README.md) y [notebook/README.md](notebook/README.md).

### Etapa / Nivel 3 — La técnica del curso: búsqueda informada A\*
**Qué mostramos:** que dentro del asistente vive un **algoritmo clásico de IA** que encuentra
el camino más corto, y lo **medimos** para demostrar que es mejor que buscar a ciegas.

**Decisiones y porqués (esta es la parte más evaluada):**
- **Modelamos la bodega como una cuadrícula 12×8.** Las estanterías son "muros" y los pasillos
  son por donde se camina. Es la forma estándar y defendible de representar un almacén.
- **Elegimos A\*** porque encuentra **siempre el camino óptimo** y, gracias a su "pista", es
  **más eficiente** que métodos que exploran a ciegas (como BFS). Otros métodos o no son
  óptimos o exploran de más.
- **La pista (heurística) es la distancia Manhattan.** Es **admisible**: nunca exagera lo que
  falta para llegar, y por eso A\* garantiza el camino óptimo. (La explicación formal está en
  [docs/DESIGN.md](docs/DESIGN.md), sección 2.3 — es la pregunta más probable en la sustentación.)
- **Comparamos A\* contra BFS** (búsqueda ciega) para evidenciar el valor de la pista: **mismo
  resultado óptimo, pero explorando ~40% menos**.
- **Para varios productos** decidimos el orden con "vecino más cercano" (ir siempre a lo más
  cerca). **Somos honestos**: esa parte es una buena aproximación, no la perfecta; la mejora
  del ~25% frente a no optimizar viene de aquí, no de A\* en sí.

**Archivos:** [src/warehouse.py](src/warehouse.py) (el plano), [src/search.py](src/search.py)
(A\* y BFS), [src/benchmark.py](src/benchmark.py) (las mediciones), [src/visualize.py](src/visualize.py)
(los dibujos del recorrido).

---

## 7. Mapa del proyecto: qué hay en cada carpeta

```
proyecto/
├── GUIA_COMPLETA.md      ← ESTE documento (el global)
├── README.md             ← resumen rápido y comandos
├── requirements.txt      ← lista de programas (librerías) que hay que instalar
│
├── data/                 ← la "base de conocimiento" del asistente
│   └── catalogo_bodega.md   (plano, políticas y los 12 productos)
│
├── src/                  ← TODO el código
│   ├── warehouse.py         (el plano de la bodega: dónde hay muros y productos)
│   ├── search.py            (A* y BFS: calcular caminos)   ← Nivel 3
│   ├── agent.py             (el asistente con IA y herramientas)  ← Nivel 2
│   ├── api.py               (publica la calculadora de rutas como servicio web)
│   ├── visualize.py         (dibuja el plano y la ruta en imágenes)
│   └── benchmark.py         (mide y arma las tablas de resultados)
│
├── tests/                ← pruebas automáticas que confirman que todo está bien
├── notebook/             ← demostración ejecutable paso a paso (Niveles 2 y 3)
│   └── PickBot.ipynb
├── workflow/             ← el flujo de N8n para importar  ← Nivel 1
│   └── pickbot_n8n.json
├── assets/               ← imágenes generadas (el plano con la ruta)
└── docs/                 ← documentos de apoyo
    ├── DESIGN.md            (justificación técnica detallada)
    ├── contenido_pptx.md    (el texto listo para las 12 diapositivas)
    └── guiones.md           (qué decir en los videos y en la sustentación)
```

Cada carpeta tiene además su propio `README.md` explicándola por dentro.

---

## 8. Cómo poner todo a funcionar (paso a paso)

> No necesitas saber programar. Solo copiar y pegar comandos en una terminal.

**Requisito previo:** tener instalado **Python 3** (versión 3.10 o superior).

**Paso 1 — Abrir una terminal en la carpeta del proyecto.**
En Linux: clic derecho dentro de la carpeta `proyecto` → "Abrir terminal aquí".

**Paso 2 — Crear el "entorno" e instalar las librerías** (solo la primera vez):
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
> `source .venv/bin/activate` hay que repetirlo cada vez que abras una terminal nueva.

**Paso 3 — Ver la parte de IA clásica (Nivel 3) funcionando, SIN necesidad de claves:**
```bash
cd src
python search.py        # muestra un camino y lo compara con la búsqueda ciega
python benchmark.py     # imprime las tablas de resultados
python visualize.py     # genera las imágenes en la carpeta assets/
```

**Paso 4 — Probar las pruebas automáticas (confirma que todo está correcto):**
```bash
cd ..                   # volver a la carpeta proyecto
python -m pytest -v     # deben pasar 36 pruebas
```

**Paso 5 (opcional) — Usar el asistente completo con IA.** Necesitas una clave de OpenAI:
```bash
export OPENAI_API_KEY="aquí-va-tu-clave"
cd src
python agent.py
```

**Paso 6 (opcional) — Publicar la calculadora de rutas como servicio web** (lo usa N8n):
```bash
cd src
uvicorn api:app --port 8000
```

---

## 9. Qué se espera mostrar en la evaluación

En la sustentación (exposición + demo en vivo + preguntas) hay que evidenciar:

1. **Que el asistente responde** preguntas del catálogo (Nivel 1 y 2).
2. **Que planifica rutas** y las **dibuja** (Nivel 3).
3. **Las métricas**: tabla A\* vs BFS (menos nodos, mismo óptimo) y mejora de la ruta.
4. **Una demo en vivo con un pedido NUEVO** (distinto al de los videos). Ejemplo sugerido:
   `["teclado", "vajilla cerámica", "hub usb", "yogurt"]`.
5. **Que cada integrante entiende su parte** (las respuestas a las preguntas típicas están en
   [src/README.md](src/README.md) y [docs/DESIGN.md](docs/DESIGN.md)).

El texto exacto para cada una de las 12 diapositivas está en
[docs/contenido_pptx.md](docs/contenido_pptx.md), y qué decir en los videos en
[docs/guiones.md](docs/guiones.md).

---

## 10. Recetas para hacer cambios comunes

> Aquí está el "cómo modificar" para cualquier persona. Tras cualquier cambio, corre
> `python -m pytest -v` para confirmar que nada se rompió.

### 10.1 Cambiar, agregar o quitar un producto
Edita **dos** archivos para mantener la coherencia:
1. [data/catalogo_bodega.md](data/catalogo_bodega.md): añade la fila del producto en la tabla
   (SKU, nombre, categoría, ubicación, etc.). Esto es lo que "lee" la IA.
2. [src/warehouse.py](src/warehouse.py): en el diccionario `PRODUCT_LOCATIONS`, añade el SKU con
   su coordenada `(x, y)`. Esto es lo que usa la calculadora de rutas.
3. (Recomendado) En [src/agent.py](src/agent.py), en `NOMBRE_A_SKU`, agrega cómo lo llamaría una
   persona (ej. `"silla": "E-5001"`), para que la IA reconozca el nombre común.

### 10.2 Cambiar el tamaño o la forma de la bodega
En [src/warehouse.py](src/warehouse.py):
- `WIDTH` y `HEIGHT` cambian el tamaño de la cuadrícula.
- `SHELVES` define dónde están las estanterías (los "muros"). Agrega o quita coordenadas.
- `DEPOT` (entrada) y `PACKING` (salida) son los puntos de inicio y fin.

### 10.3 Cambiar la "pista" (heurística) del algoritmo
En [src/warehouse.py](src/warehouse.py), la función `manhattan`. **Cuidado:** si la cambias por
una que "exagere", A\* podría dejar de dar el camino óptimo. La distancia Manhattan es la
correcta para moverse en 4 direcciones.

### 10.4 Cambiar cómo se decide el orden de varias paradas
En [src/search.py](src/search.py), la función `route_pedido` (estrategia `"nearest"`). Aquí es
donde se podría implementar la **metaheurística** (mejora futura para apuntar a más nota).

### 10.5 Cambiar lo que responde o cómo se comporta el asistente
En [src/agent.py](src/agent.py), el texto del `system` dentro de `build_agent` (la
"personalidad" e instrucciones del asistente). El modelo de IA se cambia en el parámetro
`model` (por defecto `gpt-4o-mini`).

### 10.6 Cambiar el flujo de N8n
Se hace **dentro de N8n** tras importar [workflow/pickbot_n8n.json](workflow/pickbot_n8n.json).
Pasos en [workflow/README.md](workflow/README.md). Al terminar, exporta tu propio JSON.

---

## 11. Cómo sabemos que funciona (calidad y pruebas)

El proyecto fue **revisado y probado**:
- Un revisor independiente auditó el diseño y la correctitud: **no hay errores graves**; A\* da
  el camino óptimo y la heurística es correcta.
- Hay **36 pruebas automáticas** ([tests/](tests/)) que verifican: que A\* da el óptimo, que la
  pista no exagera, casos límite (pedido vacío, producto inexistente, inicio = destino), y que
  el asistente no repite productos ni ignora en silencio los que no reconoce.
- Cualquiera puede re-verificar con `python -m pytest -v`.

Los detalles de la revisión y las correcciones aplicadas están en [docs/DESIGN.md](docs/DESIGN.md)
(sección 6, "Riesgos y mitigaciones").

---

## 12. Lo que falta por hacer (tareas humanas)

El código y la documentación están listos. Lo que depende del grupo:
1. **Conseguir una clave de OpenAI** y ponerla (`OPENAI_API_KEY`) para usar la IA.
2. **Montar el flujo en N8n** real, conectar las credenciales y **exportar tu propio JSON**.
3. **Grabar los dos videos** (uno de N8n, uno de LangChain) siguiendo [docs/guiones.md](docs/guiones.md).
4. **Llenar la plantilla PowerPoint** oficial con el texto de [docs/contenido_pptx.md](docs/contenido_pptx.md)
   (poner nombres, correos y los enlaces de los videos).
5. **Ensayar la sustentación**: cada integrante dueño de su parte, y preparar la demo en vivo
   con un pedido nuevo.

> Con esto se cubren los tres niveles y se apunta a la nota máxima (5.0). Para subir aún más el
> nivel técnico, la mejora futura sugerida es implementar una **metaheurística** (Algoritmo
> Genético o PSO) para el orden de las paradas (ver receta 10.4).
