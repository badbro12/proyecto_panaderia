"""
CRUD completo para la tabla 'productos' (Problema 1).
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
import pymysql
from db import get_connection, limpiar_fila, limpiar_filas

productos_bp = Blueprint("productos", __name__, url_prefix="/api/productos")


@productos_bp.route("", methods=["GET"])
def listar_productos():
    categoria = (request.args.get("categoria") or "").strip()
    buscar = (request.args.get("buscar") or "").strip()

    sql = """
        SELECT p.id, p.nombre, p.categoria, p.stock_terminado,
               COUNT(r.id) AS total_ingredientes
        FROM productos p
        LEFT JOIN recetas r ON p.id = r.producto_id
        WHERE 1=1
    """
    params = []

    if categoria:
        sql += " AND p.categoria = %s"
        params.append(categoria)
    if buscar:
        sql += " AND (p.nombre LIKE %s OR p.categoria LIKE %s)"
        params.extend([f"%{buscar}%", f"%{buscar}%"])

    sql += " GROUP BY p.id, p.nombre, p.categoria, p.stock_terminado ORDER BY p.id ASC"

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(sql, tuple(params))
            productos = limpiar_filas(cursor.fetchall())
        return jsonify(productos), 200
    finally:
        conn.close()


@productos_bp.route("/<int:producto_id>", methods=["GET"])
def obtener_producto(producto_id):
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM productos WHERE id = %s", (producto_id,))
            producto = limpiar_fila(cursor.fetchone())
        if not producto:
            return jsonify({"error": "Producto no encontrado."}), 404
        return jsonify(producto), 200
    finally:
        conn.close()


@productos_bp.route("/<int:producto_id>/receta", methods=["GET"])
def obtener_receta_producto(producto_id):
    """Devuelve los ingredientes y cantidades necesarias por cada unidad del producto."""
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, nombre, categoria, stock_terminado FROM productos WHERE id = %s",
                (producto_id,),
            )
            producto = limpiar_fila(cursor.fetchone())
            if not producto:
                return jsonify({"error": "Producto no encontrado."}), 404

            cursor.execute(
                """
                SELECT r.id AS receta_id,
                       r.ingrediente_id,
                       i.nombre AS ingrediente_nombre,
                       i.unidad_medida,
                       r.cantidad_requerida,
                       i.stock_actual
                FROM recetas r
                INNER JOIN ingredientes i ON r.ingrediente_id = i.id
                WHERE r.producto_id = %s
                ORDER BY i.nombre ASC
                """,
                (producto_id,),
            )
            ingredientes = limpiar_filas(cursor.fetchall())

        return jsonify({"producto": producto, "receta": ingredientes}), 200
    finally:
        conn.close()


@productos_bp.route("", methods=["POST"])
@jwt_required()
def crear_producto():
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get("nombre") or "").strip()
    categoria = (datos.get("categoria") or "").strip()
    stock_terminado = datos.get("stock_terminado", 0)

    if not nombre or not categoria:
        return jsonify({"error": "El nombre y la categoría son obligatorios."}), 400
    try:
        stock_terminado = int(stock_terminado)
        if stock_terminado < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "El stock terminado debe ser un número entero mayor o igual a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO productos (nombre, categoria, stock_terminado) VALUES (%s, %s, %s)",
                (nombre, categoria, stock_terminado),
            )
            nuevo_id = cursor.lastrowid
        conn.commit()
        return jsonify({"mensaje": "Producto registrado correctamente.", "id": nuevo_id}), 201
    finally:
        conn.close()


@productos_bp.route("/<int:producto_id>", methods=["PUT"])
@jwt_required()
def actualizar_producto(producto_id):
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get("nombre") or "").strip()
    categoria = (datos.get("categoria") or "").strip()
    stock_terminado = datos.get("stock_terminado")

    if not nombre or not categoria or stock_terminado is None:
        return jsonify({"error": "Nombre, categoría y stock terminado son obligatorios."}), 400
    try:
        stock_terminado = int(stock_terminado)
        if stock_terminado < 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"error": "El stock terminado debe ser un entero mayor o igual a 0."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "UPDATE productos SET nombre = %s, categoria = %s, stock_terminado = %s WHERE id = %s",
                (nombre, categoria, stock_terminado, producto_id),
            )
            if cursor.rowcount == 0:
                return jsonify({"error": "Producto no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": "Producto actualizado correctamente."}), 200
    finally:
        conn.close()


@productos_bp.route("/<int:producto_id>", methods=["DELETE"])
@jwt_required()
def eliminar_producto(producto_id):
    claims = get_jwt()
    if claims.get("rol") != "admin":
        return jsonify({"error": "Solo un administrador puede eliminar productos."}), 403

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute("DELETE FROM productos WHERE id = %s", (producto_id,))
            if cursor.rowcount == 0:
                return jsonify({"error": "Producto no encontrado."}), 404
        conn.commit()
        return jsonify({"mensaje": "Producto eliminado correctamente."}), 200
    except pymysql.IntegrityError:
        conn.rollback()
        return jsonify({
            "error": "No se puede eliminar este producto porque ya tiene recetas o lotes de producción asociados."
        }), 409
    finally:
        conn.close()
