# Manual y Catálogo — Bodega Central "PickBot"

> Base de conocimiento usada por el agente RAG (Niveles 1 y 2).
> Cada producto tiene un **SKU**, una **ubicación** (pasillo-columna en el plano) y datos logísticos.

## 1. Plano de la bodega

La bodega es una cuadrícula de 12 columnas x 8 filas (coordenadas `(x, y)` con origen
`(0,0)` en la esquina inferior izquierda). Las **estanterías** son obstáculos por los que
no se puede caminar; los **pasillos** son las celdas transitables.

- **Muelle de entrada / punto de inicio (DEPOT):** celda `(0, 0)`.
- **Zona de empaque / salida (PACKING):** celda `(11, 0)`.
- Las estanterías ocupan bloques en `x = 2,3 / 5,6 / 8,9` entre `y = 1..6`.
- Cada producto se recoge desde la celda de pasillo **adyacente** a su estantería.

## 2. Políticas de operación

- **Horario de picking:** 6:00 a 22:00. Fuera de horario se requiere autorización del supervisor.
- **Prioridad:** los pedidos marcados `URGENTE` se arman antes que los `NORMAL`.
- **Productos frágiles** (categoría `FRAGIL`) se recogen de últimas en la ruta para que queden encima.
- **Productos refrigerados** (categoría `FRIO`) tienen máximo 15 minutos fuera de cámara.
- **Capacidad del carro de picking:** 25 unidades o 30 kg, lo que se alcance primero.
- **Reabastecimiento:** cuando el stock baja de `stock_minimo`, se genera orden de reposición.

## 3. Catálogo de productos

| SKU    | Nombre                  | Categoría | Ubicación (x,y) | Pasillo | Stock | Stock mínimo | Peso (kg) |
|--------|-------------------------|-----------|-----------------|---------|-------|--------------|-----------|
| A-1001 | Teclado mecánico        | ELECTRO   | (1, 5)          | P1      | 120   | 20           | 0.9       |
| A-1002 | Mouse inalámbrico       | ELECTRO   | (1, 3)          | P1      | 200   | 30           | 0.2       |
| A-1003 | Monitor 24"             | ELECTRO   | (1, 1)          | P1      | 45    | 10           | 4.5       |
| B-2001 | Cable HDMI 2m           | ACCESO    | (4, 6)          | P2      | 300   | 50           | 0.3       |
| B-2002 | Adaptador USB-C         | ACCESO    | (4, 4)          | P2      | 180   | 40           | 0.1       |
| B-2003 | Hub USB 4 puertos       | ACCESO    | (4, 2)          | P2      | 90    | 15           | 0.4       |
| C-3001 | Café molido 1kg         | FRIO      | (7, 6)          | P3      | 60    | 20           | 1.0       |
| C-3002 | Leche larga vida        | FRIO      | (7, 4)          | P3      | 150   | 40           | 1.1       |
| C-3003 | Yogurt griego           | FRIO      | (7, 2)          | P3      | 80    | 25           | 0.5       |
| D-4001 | Copa de vidrio (set)    | FRAGIL    | (10, 6)         | P4      | 70    | 15           | 1.8       |
| D-4002 | Bombilla LED            | FRAGIL    | (10, 4)         | P4      | 220   | 50           | 0.2       |
| D-4003 | Vajilla cerámica        | FRAGIL    | (10, 2)         | P4      | 40    | 10           | 3.2       |

## 4. Procedimiento de picking (resumen)

1. El operario recibe el pedido (lista de SKUs y cantidades).
2. El sistema valida stock y políticas (frágil/frío/urgente).
3. Se calcula la **ruta óptima** desde el DEPOT, visitando cada ubicación, hasta PACKING.
4. El operario recorre la ruta y escanea cada producto.
5. En PACKING se empaca respetando frágiles arriba y refrigerados al final.

## 5. Preguntas frecuentes (para el RAG)

- **¿Dónde está el monitor 24"?** En el pasillo P1, ubicación (1,1).
- **¿Qué productos son frágiles?** Copa de vidrio, bombilla LED y vajilla cerámica (pasillo P4).
- **¿Cuál es el horario de picking?** De 6:00 a 22:00.
- **¿Cuánto puede cargar el carro?** 25 unidades o 30 kg.
- **¿Qué hago con productos refrigerados?** No deben estar más de 15 minutos fuera de cámara; se recogen al final.
