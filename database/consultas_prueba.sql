-- =====================================================================
-- CONSULTAS SQL DE VERIFICACIÓN — SISTEMA DE CONTROL DE PRODUCCIÓN
-- Base de datos: panaderia_api
-- Demostración de JOINs, filtros WHERE y funciones de agregación
-- =====================================================================
USE panaderia_api;

-- PROBLEMA 1: Consultar productos junto con sus ingredientes y receta (JOIN de 3 tablas)
SELECT p.nombre AS producto,
       p.categoria,
       i.nombre AS ingrediente,
       r.cantidad_requerida,
       i.unidad_medida
FROM recetas r
INNER JOIN productos p ON r.producto_id = p.id
INNER JOIN ingredientes i ON r.ingrediente_id = i.id
ORDER BY p.nombre, i.nombre;

-- PROBLEMA 2 y 4: Historial de lotes de producción filtrado por producto y rango de fechas
SELECT l.id AS lote_id,
       p.nombre AS producto,
       l.cantidad_producida,
       l.fecha_produccion,
       l.responsable,
       l.estado
FROM lotes_produccion l
INNER JOIN productos p ON l.producto_id = p.id
WHERE l.fecha_produccion BETWEEN '2026-11-01 00:00:00' AND '2026-12-31 23:59:59'
ORDER BY l.fecha_produccion DESC;

-- PROBLEMA 3: Detalle de consumo real de ingredientes por lote producido
SELECT c.lote_id,
       p.nombre AS producto,
       i.nombre AS ingrediente,
       c.cantidad_usada,
       i.unidad_medida,
       c.fecha_registro
FROM consumo_ingredientes c
INNER JOIN lotes_produccion l ON c.lote_id = l.id
INNER JOIN productos p ON l.producto_id = p.id
INNER JOIN ingredientes i ON c.ingrediente_id = i.id
ORDER BY c.lote_id, i.nombre;

-- PROBLEMA 5A: Reporte agregado de productos elaborados (COUNT, SUM, GROUP BY)
SELECT p.nombre AS producto,
       p.categoria,
       p.stock_terminado,
       COUNT(l.id) AS total_lotes,
       COALESCE(SUM(l.cantidad_producida), 0) AS total_unidades_producidas
FROM productos p
LEFT JOIN lotes_produccion l
       ON p.id = l.producto_id AND l.estado != 'cancelado'
GROUP BY p.id, p.nombre, p.categoria, p.stock_terminado
ORDER BY total_unidades_producidas DESC;

-- PROBLEMA 5B: Reporte agregado de consumo total de ingredientes (COUNT, SUM, GROUP BY)
SELECT i.nombre AS ingrediente,
       i.unidad_medida,
       i.stock_actual,
       COUNT(c.id) AS lotes_donde_se_uso,
       COALESCE(SUM(c.cantidad_usada), 0) AS total_consumido
FROM ingredientes i
LEFT JOIN consumo_ingredientes c ON i.id = c.ingrediente_id
GROUP BY i.id, i.nombre, i.unidad_medida, i.stock_actual
ORDER BY total_consumido DESC;
