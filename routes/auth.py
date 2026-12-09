"""
Rutas de autenticación y manejo de sesiones con JWT (JSON Web Token).
Endpoints:
  - POST /api/auth/register -> Registrar un nuevo usuario
  - POST /api/auth/login    -> Iniciar sesión y obtener token JWT
  - GET  /api/auth/perfil   -> Ver datos del usuario autenticado (requiere JWT)
"""
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
)
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql
from db import get_connection

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    """Registra un nuevo usuario en la base de datos con contraseña encriptada."""
    datos = request.get_json(silent=True) or {}
    nombre = (datos.get("nombre") or "").strip()
    username = (datos.get("username") or "").strip().lower()
    password = datos.get("password") or ""
    rol = (datos.get("rol") or "panadero").strip().lower()

    if not nombre or not username or not password:
        return jsonify({"error": "Debes completar nombre, usuario y contraseña."}), 400
    if len(password) < 4:
        return jsonify({"error": "La contraseña debe tener al menos 4 caracteres."}), 400
    if rol not in ("admin", "panadero"):
        rol = "panadero"

    password_hash = generate_password_hash(password, method="pbkdf2:sha256")
    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "INSERT INTO usuarios (nombre, username, password_hash, rol) VALUES (%s, %s, %s, %s)",
                (nombre, username, password_hash, rol),
            )
            nuevo_id = cursor.lastrowid
        conn.commit()
        return jsonify({
            "mensaje": "Usuario registrado correctamente.",
            "usuario": {
                "id": nuevo_id,
                "nombre": nombre,
                "username": username,
                "rol": rol,
            },
        }), 201
    except pymysql.IntegrityError:
        conn.rollback()
        return jsonify({"error": "El nombre de usuario ya existe. Elige otro."}), 409
    finally:
        conn.close()


@auth_bp.route("/login", methods=["POST"])
def login():
    """Valida usuario y contraseña, y genera un token JWT válido por 8 horas."""
    datos = request.get_json(silent=True) or {}
    username = (datos.get("username") or "").strip().lower()
    password = datos.get("password") or ""

    if not username or not password:
        return jsonify({"error": "Ingresa tu usuario y contraseña."}), 400

    conn = get_connection()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id, nombre, username, password_hash, rol FROM usuarios WHERE username = %s",
                (username,),
            )
            usuario = cursor.fetchone()

        if not usuario or not check_password_hash(usuario["password_hash"], password):
            return jsonify({"error": "Usuario o contraseña incorrectos."}), 401

        # En Flask-JWT-Extended la identidad (sub) debe ser una cadena de texto
        token = create_access_token(
            identity=str(usuario["id"]),
            additional_claims={
                "username": usuario["username"],
                "nombre": usuario["nombre"],
                "rol": usuario["rol"],
            },
        )
        return jsonify({
            "mensaje": "Inicio de sesión exitoso.",
            "access_token": token,
            "usuario": {
                "id": usuario["id"],
                "nombre": usuario["nombre"],
                "username": usuario["username"],
                "rol": usuario["rol"],
            },
        }), 200
    finally:
        conn.close()


@auth_bp.route("/perfil", methods=["GET"])
@jwt_required()
def perfil():
    """Devuelve los datos del usuario autenticado usando su token JWT."""
    user_id = get_jwt_identity()
    claims = get_jwt()
    return jsonify({
        "id": int(user_id),
        "username": claims.get("username"),
        "nombre": claims.get("nombre"),
        "rol": claims.get("rol"),
    }), 200
