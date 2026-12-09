"""
CRUD completo para la tabla 'ingredientes' (Problema 1 y control de stock).
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
import pymysql
from db import get_connection, limpiar_fila, limpiar_filas

ingredientes_bp = Blueprint("ingredientes", __name__, url_prefix="/api/ingredientes")


@ingredientes_bp.route("", methods=["GET"])
def listar_ingredientes():
    buscar = (request.args.get("buscar") or "").strip()
    sql = "SELECT id, nombre, unidad_medida, stock_actual FROM ingredientes WHERE 1=1"
    params = []
    if buscar:
        sql += " AND nombre LIKE %s"
        params.append(f"%{buscar}%")
    sql += " ORDER BY id ASC"

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            ingredientes = limpiar_filas(cursor.fetchall())
        return jsonify(ingredientes), 200
    finally:
        conn.close()


@ingredientes_bp.route("/<int:ingrediente_id>", methods=["GET"])
def obtener_ingrediente(ingrediente_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, nombre, unidad_medida, stock_actual FROM ingredientes WHERE id = %s",
                (ingrediente_id,),
            )
            ingrediente = limpiar_fila(cursor.fetchone())
        if not ingrediente:
            return jsonify({"error": "Ingrediente no encontrado."}), 404
        return jsonify(ingrediente), 200
    finally:
        conn.close()


@ingredientes_bp.route("", methods=["POST"])
@jwt_required()
def crear_ingrediente():
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get("nombre") or "").strip()
    unidad_medida = (datos.get("unidad_medida") or "").strip()
    stock_actual = datos.get("stock_actual", 0)

    if not nombre or not unidad_medida:
        return jsonify({"error": "El nombre y la unidad de medida son obligatorios."}), 400
    try:
        stock_actual = float(stock_actual)
        if stock_actual < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "El stock actual debe ser un número mayor o igual a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO ingredientes (nombre, unidad_medida, stock_actual) VALUES (%s, %s, %s)",
                (nombre, unidad_medida, stock_actual),
            )
            nuevo_id = cursor.lastrowid
        conn.commit()
        return jsonify({"mensaje": "Ingrediente registrado correctamente.", "id": nuevo_id}), 201
    finally:
        conn.close()


@ingredientes_bp.route("/<int:ingrediente_id>", methods=["PUT"])
@jwt_required()
def actualizar_ingrediente(ingrediente_id):
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get("nombre") or "").strip()
    unidad_medida = (datos.get("unidad_medida") or "").strip()
    stock_actual = datos.get("stock_actual")

    if not nombre or not unidad_medida or stock_actual is None:
        return jsonify({"error": "Nombre, unidad de medida y stock actual son obligatorios."}), 400
    try:
        stock_actual = float(stock_actual)
        if stock_actual < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "El stock actual debe ser un número mayor o igual a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE ingredientes SET nombre = %s, unidad_medida = %s, stock_actual = %s WHERE id = %s",
                (nombre, unidad_medida, stock_actual, ingrediente_id),
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Ingrediente no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": "Ingrediente actualizado correctamente."}), 200
    finally:
        conn.close()


@ingredientes_bp.route("/<int:ingrediente_id>/reponer", methods=["PUT"])
@jwt_required()
def reponer_stock(ingrediente_id):
    """Suma una cantidad comprada al stock actual del ingrediente."""
    datos = request.get_json(silent=True) or {}
    try:
        cantidad = float(datos.get("cantidad", 0))
        if cantidad <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "La cantidad a reponer debe ser mayor a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE ingredientes SET stock_actual = stock_actual + %s WHERE id = %s",
                (cantidad, ingrediente_id),
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Ingrediente no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": f"Stock repuesto (+{cantidad}) correctamente."}), 200
    finally:
        conn.close()


@ingredientes_bp.route("/<int:ingrediente_id>", methods=["DELETE"])
@jwt_required()
def eliminar_ingrediente(ingrediente_id):
    claims = get_jwt()
    if claims.get("rol") != "admin":
        return jsonify({"error": "Solo un administrador puede eliminar ingredientes."}), 403

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM ingredientes WHERE id = %s", (ingrediente_id,))
            if cursor.rowcount == 0:
                return jsonify({"error": "Ingrediente no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": "Ingrediente eliminado correctamente."}), 200
    except pymysql.IntegrityError:
        conn.rollback()
        return jsonify({
            "error": "No se puede eliminar este ingrediente porque se usa en recetas o registros de consumo."
        }), 409
    finally:
        conn.close()
