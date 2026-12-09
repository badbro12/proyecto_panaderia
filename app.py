"""
Punto de entrada principal del Sistema de Control de Producción para una Panadería.
Proyecto Final — Programación Web III (II/2026) — UMSA Carrera de Informática.
"""
import mimetypes

# Asegura MIME types correctos en Windows para archivos estáticos
mimetypes.init()
mimetypes.add_type("text/css", ".css", strict=True)
mimetypes.add_type("application/javascript", ".js", strict=True)

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager
import pymysql

from config import Config
from db import init_database, get_active_port

# Importamos los Blueprints (módulos de rutas)
from routes.auth import auth_bp
from routes.productos import productos_bp
from routes.ingredientes import ingredientes_bp
from routes.recetas import recetas_bp
from routes.produccion import produccion_bp
from routes.reportes import reportes_bp

app = Flask(__name__)
app.config.from_object(Config)
app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 0

# Habilitamos CORS
CORS(app)

# Inicializamos el gestor de tokens JWT
jwt = JWTManager(app)


# Garantiza que Windows/Chrome nunca bloqueen el CSS o JS por MIME type ni sirvan caché viejo
@app.after_request
def asegurar_headers_estaticos(response):
    if request.path.endswith(".css"):
        response.headers["Content-Type"] = "text/css; charset=utf-8"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    elif request.path.endswith(".js"):
        response.headers["Content-Type"] = "application/javascript; charset=utf-8"
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response


# =========================================================================
# MANEJADORES CLAROS DE ERRORES (JWT, MYSQL Y SERVIDOR)
# =========================================================================
@jwt.unauthorized_loader
def token_faltante(motivo):
    return jsonify({"error": "Acceso denegado. Inicia sesión para obtener un token JWT."}), 401


@jwt.invalid_token_loader
def token_invalido(motivo):
    return jsonify({"error": "Token JWT inválido. Vuelve a iniciar sesión."}), 401


@jwt.expired_token_loader
def token_expirado(jwt_header, jwt_payload):
    return jsonify({"error": "Tu sesión (token JWT) ha expirado. Inicia sesión nuevamente."}), 401


@app.errorhandler(pymysql.err.OperationalError)
def error_conexion_mysql(e):
    codigo = e.args[0] if e.args else 0
    if codigo in (2003, 2002):
        msg = "No se pudo conectar a MySQL. Abre XAMPP Control Panel y presiona 'Start' en MySQL."
    elif codigo == 1045:
        msg = "Usuario o contraseña de MySQL incorrectos. Revisa DB_USER y DB_PASSWORD en config.py."
    elif codigo == 1049:
        msg = f"La base de datos '{Config.DB_NAME}' no existe. Reinicia app.py o importa database/panaderia_api.sql."
    else:
        msg = f"Error de base de datos MySQL ({codigo}): {e.args[1] if len(e.args) > 1 else str(e)}"
    return jsonify({"error": msg, "tipo": "db_error"}), 503


@app.errorhandler(Exception)
def error_general(e):
    app.logger.exception("Error inesperado en la API:")
    return jsonify({"error": f"Error interno del servidor: {str(e)}", "tipo": "server_error"}), 500


# =========================================================================
# REGISTRO DE RUTAS
# =========================================================================
app.register_blueprint(auth_bp)
app.register_blueprint(productos_bp)
app.register_blueprint(ingredientes_bp)
app.register_blueprint(recetas_bp)
app.register_blueprint(produccion_bp)
app.register_blueprint(reportes_bp)


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/api/estado")
def estado_api():
    """Verifica la conexión con MySQL y, si es necesario, inicializa las tablas automáticamente."""
    ok, detalle = init_database()
    if ok:
        return jsonify({
            "sistema": "Control de Producción para una Panadería",
            "estado": "activo",
            "bd_conectada": True,
            "base_datos": Config.DB_NAME,
            "puerto": get_active_port(),
            "detalle": detalle,
        }), 200
    return jsonify({
        "sistema": "Control de Producción para una Panadería",
        "estado": "sin_bd",
        "bd_conectada": False,
        "error": "No se pudo conectar a MySQL. Abre XAMPP y presiona 'Start' en MySQL.",
        "detalle": detalle,
    }), 503


if __name__ == "__main__":
    ok, detalle = init_database()
    print("=" * 68)
    print("  SISTEMA DE CONTROL DE PRODUCCIÓN - PANADERÍA (Flask + MySQL + JWT)")
    if ok:
        print(f"  [OK] Base de datos lista: {detalle}")
    else:
        print(f"  [AVISO] MySQL aún no responde: {detalle}")
        print("  -> Abre XAMPP, inicia MySQL y luego recarga http://127.0.0.1:5000")
    print("  Abre en tu navegador: http://127.0.0.1:5000")
    print("  Usuarios de prueba  : admin / admin123  |  panadero / panadero123")
    print("=" * 68)
    app.run(debug=True, host="127.0.0.1", port=5000)
