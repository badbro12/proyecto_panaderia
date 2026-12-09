"""
Gestión de Lotes de Producción y Consumo Automático de Ingredientes (Problemas 2, 3 y 4).
Todo el descuento de materia prima y actualización de stock terminado corre en una transacción SQL.
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
from db import get_connection, limpiar_fila, limpiar_filas

produccion_bp = Blueprint("produccion", __name__, url_prefix="/api")


@produccion_bp.route("/lotes", methods=["GET"])
def listar_lotes():
    """Lista el historial de lotes con filtros opcionales por producto, estado y fechas (Problema 4)."""
    producto_id = request.args.get("producto_id")
    estado = (request.args.get("estado") or "").strip()
    fecha_inicio = (request.args.get("fecha_inicio") or "").strip()
    fecha_fin = (request.args.get("fecha_fin") or "").strip()

    sql = """
        SELECT l.id,
               l.producto_id,
               p.nombre AS producto_nombre,
               p.categoria AS producto_categoria,
               l.cantidad_producida,
               l.fecha_produccion,
               l.responsable,
               l.estado
        FROM lotes_produccion l
        INNER JOIN productos p ON l.producto_id = p.id
        WHERE 1=1
    """
    params = []

    if producto_id:
        sql += " AND l.producto_id = %s"
        params.append(producto_id)
    if estado in ("en_proceso", "finalizado", "cancelado"):
        sql += " AND l.estado = %s"
        params.append(estado)
    if fecha_inicio:
        sql += " AND DATE(l.fecha_produccion) >= %s"
        params.append(fecha_inicio)
    if fecha_fin:
        sql += " AND DATE(l.fecha_produccion) <= %s"
        params.append(fecha_fin)

    sql += " ORDER BY l.fecha_produccion DESC, l.id DESC"

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            lotes = limpiar_filas(cursor.fetchall())
        return jsonify(lotes), 200
    finally:
        conn.close()


@produccion_bp.route("/lotes/<int:lote_id>", methods=["GET"])
def detalle_lote(lote_id):
    """Obtiene un lote específico junto con el detalle de ingredientes consumidos."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT l.id, l.producto_id, p.nombre AS producto_nombre,
                       l.cantidad_producida, l.fecha_produccion, l.responsable, l.estado
                FROM lotes_produccion l
                INNER JOIN productos p ON l.producto_id = p.id
                WHERE l.id = %s
                """,
                (lote_id,),
            )
            lote = limpiar_fila(cursor.fetchone())
            if not lote:
                return jsonify({"error": "Lote de producción no encontrado."}), 404

            cursor.execute(
                """
                SELECT c.id, c.ingrediente_id,
                       i.nombre AS ingrediente_nombre,
                       i.unidad_medida,
                       c.cantidad_usada,
                       c.fecha_registro
                FROM consumo_ingredientes c
                INNER JOIN ingredientes i ON c.ingrediente_id = i.id
                WHERE c.lote_id = %s
                ORDER BY i.nombre ASC
                """,
                (lote_id,),
            )
            consumos = limpiar_filas(cursor.fetchall())

        return jsonify({"lote": lote, "consumos": consumos}), 200
    finally:
        conn.close()


@produccion_bp.route("/lotes", methods=["POST"])
@jwt_required()
def crear_lote():
    """Registra un nuevo lote de producción y descuenta automáticamente los ingredientes según la receta."""
    datos = request.get_json(silent=True) or {}
    claims = get_jwt()

    producto_id = datos.get("producto_id")
    cantidad_producida = datos.get("cantidad_producida")
    responsable = (datos.get("responsable") or claims.get("nombre") or "").strip()
    estado = (datos.get("estado") or "finalizado").strip()
    fecha_produccion = (datos.get("fecha_produccion") or "").strip()

    if not producto_id or not cantidad_producida or not responsable:
        return jsonify({"error": "Producto, cantidad producida y responsable son obligatorios."}), 400
    if estado not in ("en_proceso", "finalizado"):
        return jsonify({"error": "El estado inicial debe ser 'en_proceso' o 'finalizado'."}), 400
    try:
        cantidad_producida = int(cantidad_producida)
        if cantidad_producida <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "La cantidad producida debe ser un entero mayor a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, nombre FROM productos WHERE id = %s", (producto_id,))
            producto = cursor.fetchone()
            if not producto:
                return jsonify({"error": "El producto seleccionado no existe."}), 404

            cursor.execute(
                """
                SELECT r.ingrediente_id,
                       r.cantidad_requerida,
                       i.nombre AS ingrediente_nombre,
                       i.unidad_medida,
                       i.stock_actual
                FROM recetas r
                INNER JOIN ingredientes i ON r.ingrediente_id = i.id
                WHERE r.producto_id = %s
                """,
                (producto_id,),
            )
            receta = limpiar_filas(cursor.fetchall())
            if not receta:
                return jsonify({
                    "error": f"El producto '{producto['nombre']}' no tiene una receta registrada. Agrega sus ingredientes primero."
                }), 400

            faltantes = []
            consumos_plan = []
            for item in receta:
                requerido_total = round(item["cantidad_requerida"] * cantidad_producida, 2)
                if item["stock_actual"] < requerido_total:
                    faltantes.append(
                        f"{item['ingrediente_nombre']}: necesitas {requerido_total} {item['unidad_medida']} y hay {item['stock_actual']} {item['unidad_medida']}"
                    )
                consumos_plan.append((item["ingrediente_id"], requerido_total))

            if faltantes:
                return jsonify({
                    "error": "Stock insuficiente de ingredientes para producir este lote.",
                    "detalles": faltantes,
                }), 400

            if fecha_produccion:
                fecha_sql = fecha_produccion.replace("T", " ")
                if len(fecha_sql) == 16:
                    fecha_sql += ":00"
                cursor.execute(
                    """
                    INSERT INTO lotes_produccion (producto_id, cantidad_producida, fecha_produccion, responsable, estado)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (producto_id, cantidad_producida, fecha_sql, responsable, estado),
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO lotes_produccion (producto_id, cantidad_producida, responsable, estado)
                    VALUES (%s, %s, %s, %s)
                    """,
                    (producto_id, cantidad_producida, responsable, estado),
                )
            lote_id = cursor.lastrowid

            for ing_id, cant_usada in consumos_plan:
                cursor.execute(
                    "UPDATE ingredientes SET stock_actual = stock_actual - %s WHERE id = %s",
                    (cant_usada, ing_id),
                )
                cursor.execute(
                    "INSERT INTO consumo_ingredientes (lote_id, ingrediente_id, cantidad_usada) VALUES (%s, %s, %s)",
                    (lote_id, ing_id, cant_usada),
                )

            if estado == "finalizado":
                cursor.execute(
                    "UPDATE productos SET stock_terminado = stock_terminado + %s WHERE id = %s",
                    (cantidad_producida, producto_id),
                )

        conn.commit()
        return jsonify({
            "mensaje": f"Lote #{lote_id} registrado. Se descontaron los ingredientes y se actualizó el stock.",
            "lote_id": lote_id,
        }), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"Error al registrar el lote: {str(e)}"}), 500
    finally:
        conn.close()


@produccion_bp.route("/lotes/<int:lote_id>", methods=["PUT"])
@jwt_required()
def actualizar_lote(lote_id):
    """Permite actualizar el responsable o el estado del lote."""
    datos = request.get_json(silent=True) or {}
    nuevo_estado = (datos.get("estado") or "").strip()
    responsable = (datos.get("responsable") or "").strip()

    if nuevo_estado not in ("en_proceso", "finalizado", "cancelado"):
        return jsonify({"error": "Estado inválido. Usa: en_proceso, finalizado o cancelado."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM lotes_produccion WHERE id = %s", (lote_id,))
            lote = cursor.fetchone()
            if not lote:
                return jsonify({"error": "Lote no encontrado."}), 404

            estado_anterior = lote["estado"]
            resp_final = responsable if responsable else lote["responsable"]

            if estado_anterior != "finalizado" and nuevo_estado == "finalizado":
                cursor.execute(
                    "UPDATE productos SET stock_terminado = stock_terminado + %s WHERE id = %s",
                    (lote["cantidad_producida"], lote["producto_id"]),
                )
            elif estado_anterior == "finalizado" and nuevo_estado != "finalizado":
                cursor.execute(
                    "UPDATE productos SET stock_terminado = GREATEST(stock_terminado - %s, 0) WHERE id = %s",
                    (lote["cantidad_producida"], lote["producto_id"]),
                )

            cursor.execute(
                "UPDATE lotes_produccion SET estado = %s, responsable = %s WHERE id = %s",
                (nuevo_estado, resp_final, lote_id),
            )
        conn.commit()
        return jsonify({"mensaje": f"Lote #{lote_id} actualizado a '{nuevo_estado}'."}), 200
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"Error al actualizar el lote: {str(e)}"}), 500
    finally:
        conn.close()


@produccion_bp.route("/lotes/<int:lote_id>", methods=["DELETE"])
@jwt_required()
def eliminar_lote(lote_id):
    """Elimina un lote y revierte los movimientos de stock (solo administrador)."""
    claims = get_jwt()
    if claims.get("rol") != "admin":
        return jsonify({"error": "Solo un administrador puede eliminar lotes de producción."}), 403

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM lotes_produccion WHERE id = %s", (lote_id,))
            lote = cursor.fetchone()
            if not lote:
                return jsonify({"error": "Lote no encontrado."}), 404

            if lote["estado"] == "finalizado":
                cursor.execute(
                    "UPDATE productos SET stock_terminado = GREATEST(stock_terminado - %s, 0) WHERE id = %s",
                    (lote["cantidad_producida"], lote["producto_id"]),
                )

            cursor.execute(
                "SELECT ingrediente_id, cantidad_usada FROM consumo_ingredientes WHERE lote_id = %s",
                (lote_id,),
            )
            for c in cursor.fetchall():
                cursor.execute(
                    "UPDATE ingredientes SET stock_actual = stock_actual + %s WHERE id = %s",
                    (c["cantidad_usada"], c["ingrediente_id"]),
                )

            cursor.execute("DELETE FROM consumo_ingredientes WHERE lote_id = %s", (lote_id,))
            cursor.execute("DELETE FROM lotes_produccion WHERE id = %s", (lote_id,))
        conn.commit()
        return jsonify({"mensaje": f"Lote #{lote_id} eliminado y stock revertido correctamente."}), 200
    except Exception as e:
        conn.rollback()
        return jsonify({"error": f"Error al eliminar el lote: {str(e)}"}), 500
    finally:
        conn.close()


@produccion_bp.route("/consumos", methods=["GET"])
def listar_consumos():
    """Consulta el detalle de consumo real de ingredientes por lote (Problema 3)."""
    lote_id = request.args.get("lote_id")
    ingrediente_id = request.args.get("ingrediente_id")

    sql = """
        SELECT c.id,
               c.lote_id,
               p.nombre AS producto_nombre,
               i.nombre AS ingrediente_nombre,
               i.unidad_medida,
               c.cantidad_usada,
               c.fecha_registro
        FROM consumo_ingredientes c
        INNER JOIN lotes_produccion l ON c.lote_id = l.id
        INNER JOIN productos p ON l.producto_id = p.id
        INNER JOIN ingredientes i ON c.ingrediente_id = i.id
        WHERE 1=1
    """
    params = []
    if lote_id:
        sql += " AND c.lote_id = %s"
        params.append(lote_id)
    if ingrediente_id:
        sql += " AND c.ingrediente_id = %s"
        params.append(ingrediente_id)

    sql += " ORDER BY c.fecha_registro DESC, c.id DESC"

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            consumos = limpiar_filas(cursor.fetchall())
        return jsonify(consumos), 200
    finally:
        conn.close()
