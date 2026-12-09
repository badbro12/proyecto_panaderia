# Sistema de Control de Producción para una Panadería

Proyecto Final — **Programación Web III (II/2026)**  
Universidad Mayor de San Andrés (UMSA) — Carrera de Informática  
Docente: Lic. Marcelo Aruquipa

---

## Descripción
Aplicación web completa compuesta por una **API REST en Flask**, base de datos relacional en **MySQL / MariaDB**, autenticación y control de roles con **JWT (JSON Web Token)** y un **Frontend con HTML5, Bootstrap 5 y JavaScript**.

Resuelve los 5 problemas planteados:
1. Registrar productos, ingredientes y sus recetas.
2. Registrar lotes de producción indicando cantidades, fechas, responsable y estado.
3. Controlar y descontar automáticamente el consumo de ingredientes durante la producción.
4. Consultar el historial de producción filtrado por producto, estado y rango de fechas.
5. Generar reportes agregados (SQL `JOIN`, `SUM`, `COUNT`, `GROUP BY`) de productos elaborados y consumo de ingredientes.

---

## Instalación y Puesta en Marcha (Paso a Paso)

### 1. Base de datos (XAMPP / phpMyAdmin)
1. Abre **XAMPP Control Panel** e inicia el servicio **MySQL** (y Apache para phpMyAdmin).
2. Entra a `http://localhost/phpmyadmin`.
3. Haz clic en **Importar**, selecciona el archivo `database/panaderia_api.sql` y presiona **Importar**.
   - Esto crea la base de datos `panaderia_api` con las 5 tablas originales (`productos`, `ingredientes`, `recetas`, `lotes_produccion`, `consumo_ingredientes`), los datos de prueba y la tabla `usuarios` para JWT.
4. *(Opcional)* Si tu MySQL tiene contraseña o puerto diferente al 3306, edita `config.py`.

### 2. Entorno virtual e instalación de librerías
Abre una terminal dentro de la carpeta del proyecto (`sistema_panaderia_web3`) y ejecuta:

```bash
# 1. Crear entorno virtual (aisla las librerías del proyecto)
python -m venv env

# 2. Activar entorno virtual en Windows (CMD o PowerShell)
env\Scripts\activate

# 3. Instalar las 4 librerías necesarias
pip install -r requirements.txt
```

### 3. Ejecutar el sistema
```bash
python app.py
```
Luego abre tu navegador en: **http://127.0.0.1:5000**

---

## Cuentas de Prueba (JWT y Roles)
| Usuario | Contraseña | Rol | Permisos |
| :--- | :--- | :--- | :--- |
| `admin` | `admin123` | `admin` | Acceso completo (GET, POST, PUT y DELETE) |
| `panadero` | `panadero123` | `panadero` | Consultar, crear/editar lotes, reponer stock (no puede eliminar productos/ingredientes/lotes) |

---

## Estructura del Proyecto
```text
sistema_panaderia_web3/
├── app.py                     # Punto de entrada Flask, configuración JWT y registro de rutas
├── config.py                  # Credenciales de conexión MySQL y clave JWT
├── db.py                      # Conexión PyMySQL e inicialización segura de usuarios
├── requirements.txt           # Librerías Python del proyecto
├── .gitignore                 # Evita subir la carpeta env/ y archivos temporales a GitHub
├── routes/                    # Endpoints de la API REST divididos por módulo
│   ├── auth.py                # Login, registro y perfil con JWT
│   ├── productos.py           # CRUD de productos y consulta de receta
│   ├── ingredientes.py        # CRUD de ingredientes y reposición de stock
│   ├── recetas.py             # CRUD de recetas (Producto <-> Ingrediente)
│   ├── produccion.py          # Lotes de producción + descuento automático de ingredientes
│   └── reportes.py            # Consultas SQL con JOINs, filtros y agregaciones
├── templates/
│   └── index.html             # Interfaz web en HTML5 + Bootstrap 5
├── static/
│   ├── css/styles.css         # Estilos personalizados de la panadería
│   └── js/
│       ├── api.js             # Cliente Fetch + envío de token Bearer JWT
│       └── app.js             # Lógica de tablas, modales, filtros y gráficos
├── database/
│   ├── panaderia_api.sql      # Backup completo de la base de datos
│   └── consultas_prueba.sql   # Consultas SQL demostrativas de los 5 problemas
└── docs/
    └── Informe_Proyecto_Panaderia_WebIII.docx  # Informe listo para completar carátula y capturas
```
