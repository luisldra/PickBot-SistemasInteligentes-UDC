# Manual y Catálogo — Bodega Central "PickBot"

> Base de conocimiento del agente (Niveles 1 y 2).
> Cada producto tiene un **SKU**, una **ubicación** (pasillo-columna en el plano) y datos logísticos.

## 1. Plano de la bodega

La bodega es una cuadrícula de **18 columnas x 12 filas** (coordenadas `(x, y)` con origen
`(0,0)` en la esquina inferior izquierda). Las **estanterías** son obstáculos por los que no
se puede caminar; los **pasillos** son las celdas transitables.

- **Muelle de entrada / punto de inicio (DEPOT):** celda `(0, 0)`.
- **Zona de empaque / salida (PACKING):** celda `(17, 0)`.
- Hay **6 pasillos de picking** verticales en las columnas `x = 1, 4, 7, 10, 13, 16`
  (pasillos P1 a P6), separados por bloques de estanterías de doble cara.
- Las estanterías ocupan las columnas `x = 2,3 / 5,6 / 8,9 / 11,12 / 14,15`, en las filas
  `y = 2..9`.
- Hay **corredores libres** abajo (`y = 0,1`), arriba (`y = 10,11`) y a los lados
  (`x = 0` y `x = 17`) para cruzar entre pasillos.
- Cada producto se recoge desde la celda de pasillo **adyacente** a su estantería.

### Zona bloqueada (restricción operativa)

Actualmente hay una **zona en mantenimiento** que bloquea el corredor inferior en las celdas
`(8,0), (8,1), (9,0), (9,1)`. Esto **parte el almacén en dos por abajo**: para ir de la mitad
izquierda (P1–P3) a la derecha (P4–P6) hay que desviarse por el corredor superior o por los
laterales. El planificador A\* tiene esto en cuenta y calcula el desvío automáticamente.

## 2. Políticas de operación

- **Horario de picking:** 6:00 a 22:00. Fuera de horario se requiere autorización del supervisor.
- **Prioridad:** los pedidos marcados `URGENTE` se arman antes que los `NORMAL`.
- **Productos frágiles** (categoría `FRAGIL`) se recogen de últimas en la ruta para que queden encima.
- **Productos refrigerados** (categoría `FRIO`) tienen máximo 15 minutos fuera de cámara.
- **Capacidad del carro de picking:** 25 unidades o 30 kg, lo que se alcance primero.
- **Reabastecimiento:** cuando el stock baja de `stock_minimo`, se genera orden de reposición.
- **Zonas bloqueadas:** las celdas en mantenimiento no se transitan; el sistema recalcula la
  ruta evitándolas.

## 3. Catálogo de productos

| SKU    | Nombre                  | Categoría | Ubicación (x,y) | Pasillo | Stock | Stock mínimo | Peso (kg) |
|--------|-------------------------|-----------|-----------------|---------|-------|--------------|-----------|
| A-1001 | Teclado mecánico        | ELECTRO   | (1, 9)          | P1      | 120   | 20           | 0.9       |
| A-1002 | Mouse inalámbrico       | ELECTRO   | (1, 7)          | P1      | 200   | 30           | 0.2       |
| A-1003 | Monitor 24"             | ELECTRO   | (1, 5)          | P1      | 45    | 10           | 4.5       |
| A-1004 | Webcam HD               | ELECTRO   | (1, 3)          | P1      | 110   | 25           | 0.3       |
| B-2001 | Cable HDMI 2m           | ACCESO    | (4, 9)          | P2      | 300   | 50           | 0.3       |
| B-2002 | Adaptador USB-C         | ACCESO    | (4, 7)          | P2      | 180   | 40           | 0.1       |
| B-2003 | Hub USB 4 puertos       | ACCESO    | (4, 5)          | P2      | 90    | 15           | 0.4       |
| B-2004 | Cargador 65W            | ACCESO    | (4, 3)          | P2      | 140   | 30           | 0.4       |
| C-3001 | Café molido 1kg         | FRIO      | (7, 9)          | P3      | 60    | 20           | 1.0       |
| C-3002 | Leche larga vida        | FRIO      | (7, 7)          | P3      | 150   | 40           | 1.1       |
| C-3003 | Yogurt griego           | FRIO      | (7, 5)          | P3      | 80    | 25           | 0.5       |
| C-3004 | Mantequilla 250g        | FRIO      | (7, 3)          | P3      | 95    | 30           | 0.3       |
| D-4001 | Copa de vidrio (set)    | FRAGIL    | (10, 9)         | P4      | 70    | 15           | 1.8       |
| D-4002 | Bombilla LED            | FRAGIL    | (10, 7)         | P4      | 220   | 50           | 0.2       |
| D-4003 | Vajilla cerámica        | FRAGIL    | (10, 5)         | P4      | 40    | 10           | 3.2       |
| D-4004 | Espejo decorativo       | FRAGIL    | (10, 3)         | P4      | 35    | 8            | 2.5       |
| E-5001 | Toallas (set)           | HOGAR     | (13, 9)         | P5      | 130   | 30           | 1.2       |
| E-5002 | Detergente 3L           | HOGAR     | (13, 7)         | P5      | 160   | 40           | 3.0       |
| E-5003 | Sartén antiadherente    | HOGAR     | (13, 5)         | P5      | 75    | 20           | 1.4       |
| E-5004 | Almohada viscoelástica  | HOGAR     | (13, 3)         | P5      | 90    | 20           | 0.8       |
| F-6001 | Resma de papel A4       | OFICINA   | (16, 9)         | P6      | 250   | 60           | 2.5       |
| F-6002 | Grapadora metálica      | OFICINA   | (16, 7)         | P6      | 140   | 30           | 0.6       |
| F-6003 | Carpeta archivador      | OFICINA   | (16, 5)         | P6      | 300   | 70           | 0.4       |
| F-6004 | Bolígrafos (caja x50)   | OFICINA   | (16, 3)         | P6      | 400   | 80           | 0.5       |

## 4. Procedimiento de picking (resumen)

1. El operario recibe el pedido (lista de SKUs y cantidades).
2. El sistema valida stock y políticas (frágil/frío/urgente).
3. Se calcula la **ruta óptima** desde el DEPOT, visitando cada ubicación, hasta PACKING,
   **evitando estanterías y zonas bloqueadas**.
4. El operario recorre la ruta y escanea cada producto.
5. En PACKING se empaca respetando frágiles arriba y refrigerados al final.

## 5. Preguntas frecuentes (para el agente)

- **¿Dónde está el monitor 24"?** En el pasillo P1, ubicación (1,5).
- **¿Qué productos son frágiles?** Copa de vidrio, bombilla LED, vajilla cerámica y espejo
  decorativo (pasillo P4).
- **¿Cuál es el horario de picking?** De 6:00 a 22:00.
- **¿Cuánto puede cargar el carro?** 25 unidades o 30 kg.
- **¿Qué hago con productos refrigerados?** No deben estar más de 15 minutos fuera de cámara; se recogen al final.
- **¿Hay alguna zona cerrada?** Sí, el corredor inferior entre los pasillos P3 y P4 está en
  mantenimiento; el sistema calcula la ruta evitándolo.
