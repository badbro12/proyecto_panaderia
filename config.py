"""
Archivo de configuración del Sistema de Control de Producción para una Panadería.
Con XAMPP por defecto (usuario root, sin contraseña, puerto 3306 o 3307) funciona directo.
"""
import os
from datetime import timedelta


class Config:
    # Conexión a MySQL / MariaDB (XAMPP por defecto)
    DB_HOST = os.getenv("DB_HOST", "localhost")
    DB_PORT = int(os.getenv("DB_PORT", 3306))
    DB_USER = os.getenv("DB_USER", "root")
    DB_PASSWORD = os.getenv("DB_PASSWORD", "")
    DB_NAME = os.getenv("DB_NAME", "panaderia_api")

    # Seguridad JWT (JSON Web Token)
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "clave-secreta-panaderia-umsa-2026")
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=8)
