"""
CRUD completo para la tabla 'recetas' (relación N:M entre productos e ingredientes).
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required
import pymysql
from db import get_connection, limpiar_filas

recetas_bp = Blueprint("recetas", __name__, url_prefix="/api/recetas")


@recetas_bp.route("", methods=["GET"])
def listar_recetas():
    producto_id = request.args.get("producto_id")
    sql = """
        SELECT r.id,
               r.producto_id,
               p.nombre AS producto_nombre,
               p.categoria AS producto_categoria,
               r.ingrediente_id,
               i.nombre AS ingrediente_nombre,
               i.unidad_medida,
               r.cantidad_requerida
        FROM recetas r
        INNER JOIN productos p ON r.producto_id = p.id
        INNER JOIN ingredientes i ON r.ingrediente_id = i.id
        WHERE 1=1
    """
    params = []
    if producto_id:
        sql += " AND r.producto_id = %s"
        params.append(producto_id)
    sql += " ORDER BY p.nombre ASC, i.nombre ASC"

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            recetas = limpiar_filas(cursor.fetchall())
        return jsonify(recetas), 200
    finally:
        conn.close()


@recetas_bp.route("", methods=["POST"])
@jwt_required()
def crear_receta():
    datos = request.get_json(silent=True) or {}
    producto_id = datos.get("producto_id")
    ingrediente_id = datos.get("ingrediente_id")
    cantidad_requerida = datos.get("cantidad_requerida")

    if not producto_id or not ingrediente_id or cantidad_requerida is None:
        return jsonify({"error": "Debes elegir producto, ingrediente y cantidad requerida."}), 400
    try:
        cantidad_requerida = float(cantidad_requerida)
        if cantidad_requerida <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "La cantidad requerida debe ser mayor a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO recetas (producto_id, ingrediente_id, cantidad_requerida) VALUES (%s, %s, %s)",
                (producto_id, ingrediente_id, cantidad_requerida),
            )
            nuevo_id = cursor.lastrowid
        conn.commit()
        return jsonify({"mensaje": "Ingrediente agregado a la receta.", "id": nuevo_id}), 201
    except pymysql.IntegrityError:
        conn.rollback()
        return jsonify({
            "error": "Ese ingrediente ya está asignado a este producto (o el ID no existe)."
        }), 409
    finally:
        conn.close()


@recetas_bp.route("/<int:receta_id>", methods=["PUT"])
@jwt_required()
def actualizar_receta(receta_id):
    datos = request.get_json(silent=True) or {}
    try:
        cantidad_requerida = float(datos.get("cantidad_requerida", 0))
        if cantidad_requerida <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "La cantidad requerida debe ser mayor a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE recetas SET cantidad_requerida = %s WHERE id = %s",
                (cantidad_requerida, receta_id),
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Registro de receta no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": "Receta actualizada correctamente."}), 200
    finally:
        conn.close()


@recetas_bp.route("/<int:receta_id>", methods=["DELETE"])
@jwt_required()
def eliminar_receta(receta_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM recetas WHERE id = %s", (receta_id,))
            if cursor.rowcount == 0:
                return jsonify({"error": "Registro de receta no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": "Ingrediente eliminado de la receta."}), 200
    finally:
        conn.close()
