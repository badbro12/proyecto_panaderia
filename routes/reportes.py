"""
Reportes y Consultas SQL con JOINs, filtros y funciones de agregación (Problemas 4 y 5).
"""
from flask import Blueprint, request, jsonify
from db import get_connection, limpiar_filas

reportes_bp = Blueprint("reportes", __name__, url_prefix="/api/reportes")


@reportes_bp.route("/resumen", methods=["GET"])
def resumen_general():
    """Devuelve métricas generales para las tarjetas del Dashboard."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT COUNT(*) AS total, COALESCE(SUM(stock_terminado), 0) AS stock_total FROM productos"
            )
            prod = cursor.fetchone()

            cursor.execute("SELECT COUNT(*) AS total FROM ingredientes")
            ing = cursor.fetchone()

            cursor.execute("SELECT COUNT(*) AS total FROM ingredientes WHERE stock_actual <= 5000")
            stock_bajo = cursor.fetchone()

            cursor.execute(
                """
                SELECT COUNT(*) AS total_lotes,
                       COALESCE(SUM(cantidad_producida), 0) AS unidades_producidas
                FROM lotes_produccion
                WHERE estado != 'cancelado'
                """
            )
            lotes = cursor.fetchone()

        return jsonify({
            "total_productos": int(prod["total"]),
            "stock_terminado_total": int(prod["stock_total"]),
            "total_ingredientes": int(ing["total"]),
            "ingredientes_stock_bajo": int(stock_bajo["total"]),
            "total_lotes": int(lotes["total_lotes"]),
            "unidades_producidas": int(lotes["unidades_producidas"]),
        }), 200
    finally:
        conn.close()


@reportes_bp.route("/productos-elaborados", methods=["GET"])
def reporte_productos_elaborados():
    """Reporte agregado de productos elaborados (LEFT JOIN, COUNT, SUM, GROUP BY)."""
    fecha_inicio = (request.args.get("fecha_inicio") or "").strip()
    fecha_fin = (request.args.get("fecha_fin") or "").strip()

    sql = """
        SELECT p.id,
               p.nombre AS producto,
               p.categoria,
               p.stock_terminado,
               COUNT(l.id) AS total_lotes,
               COALESCE(SUM(l.cantidad_producida), 0) AS total_unidades
        FROM productos p
        LEFT JOIN lotes_produccion l
               ON p.id = l.producto_id
              AND l.estado != 'cancelado'
    """
    params = []
    if fecha_inicio:
        sql += " AND DATE(l.fecha_produccion) >= %s"
        params.append(fecha_inicio)
    if fecha_fin:
        sql += " AND DATE(l.fecha_produccion) <= %s"
        params.append(fecha_fin)

    sql += """
        GROUP BY p.id, p.nombre, p.categoria, p.stock_terminado
        ORDER BY total_unidades DESC, p.nombre ASC
    """

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            datos = limpiar_filas(cursor.fetchall())
        for row in datos:
            row["total_lotes"] = int(row["total_lotes"])
            row["total_unidades"] = int(row["total_unidades"])
        return jsonify(datos), 200
    finally:
        conn.close()


@reportes_bp.route("/consumo-ingredientes", methods=["GET"])
def reporte_consumo_ingredientes():
    """Reporte agregado de consumo de ingredientes (LEFT JOIN, COUNT, SUM, GROUP BY)."""
    fecha_inicio = (request.args.get("fecha_inicio") or "").strip()
    fecha_fin = (request.args.get("fecha_fin") or "").strip()

    condiciones_fecha = ""
    params = []
    if fecha_inicio:
        condiciones_fecha += " AND DATE(c.fecha_registro) >= %s"
        params.append(fecha_inicio)
    if fecha_fin:
        condiciones_fecha += " AND DATE(c.fecha_registro) <= %s"
        params.append(fecha_fin)

    sql = f"""
        SELECT i.id,
               i.nombre AS ingrediente,
               i.unidad_medida,
               i.stock_actual,
               COUNT(c.id) AS veces_usado,
               COALESCE(SUM(c.cantidad_usada), 0) AS total_consumido
        FROM ingredientes i
        LEFT JOIN consumo_ingredientes c
               ON i.id = c.ingrediente_id {condiciones_fecha}
        GROUP BY i.id, i.nombre, i.unidad_medida, i.stock_actual
        ORDER BY total_consumido DESC, i.nombre ASC
    """

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            datos = limpiar_filas(cursor.fetchall())
        for row in datos:
            row["veces_usado"] = int(row["veces_usado"])
        return jsonify(datos), 200
    finally:
        conn.close()


@reportes_bp.route("/stock-bajo", methods=["GET"])
def reporte_stock_bajo():
    """Devuelve los ingredientes cuyo stock actual está por debajo del umbral."""
    try:
        umbral = float(request.args.get("umbral", 5000))
    except ValueError:
        umbral = 5000.0

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id, nombre, unidad_medida, stock_actual
                FROM ingredientes
                WHERE stock_actual <= %s
                ORDER BY stock_actual ASC
                """,
                (umbral,),
            )
            datos = limpiar_filas(cursor.fetchall())
        return jsonify(datos), 200
    finally:
        conn.close()
