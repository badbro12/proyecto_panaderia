-- phpMyAdmin SQL Dump
-- Base de datos: `panaderia_api`
-- Proyecto: Sistema de Control de Producción para una Panadería

SET SQL_MODE = "NO_AUTO_VALUE_ON_ZERO";
START TRANSACTION;
SET time_zone = "+00:00";

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!40101 SET NAMES utf8mb4 */;

--
-- Creación de la base de datos `panaderia_api`
--
CREATE DATABASE IF NOT EXISTS `panaderia_api`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_general_ci;

USE `panaderia_api`;

-- --------------------------------------------------------

--
-- 1. Estructura de tabla para `productos`
-- Registra los productos elaborados y el stock terminado disponible
--
CREATE TABLE `productos` (
  `id` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `categoria` varchar(50) NOT NULL,
  `stock_terminado` int(11) NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para `productos`
--
INSERT INTO `productos` (`id`, `nombre`, `categoria`, `stock_terminado`) VALUES
(1, 'Marraqueta', 'Panes', 100),
(2, 'Pan de Molde', 'Panes', 20),
(3, 'Empanada de Queso', 'Masitas', 50);

-- --------------------------------------------------------

--
-- 2. Estructura de tabla para `ingredientes`
-- Registra la materia prima, su unidad de medida y el stock disponible
--
CREATE TABLE `ingredientes` (
  `id` int(11) NOT NULL,
  `nombre` varchar(100) NOT NULL,
  `unidad_medida` varchar(20) NOT NULL,
  `stock_actual` decimal(10,2) NOT NULL DEFAULT 0.00
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para `ingredientes`
--
INSERT INTO `ingredientes` (`id`, `nombre`, `unidad_medida`, `stock_actual`) VALUES
(1, 'Harina de trigo', 'g', 50000.00),
(2, 'Levadura fresca', 'g', 5000.00),
(3, 'Sal', 'g', 5000.00),
(4, 'Azúcar', 'g', 20000.00),
(5, 'Mantequilla', 'g', 10000.00),
(6, 'Queso', 'g', 8000.00);

-- --------------------------------------------------------

--
-- 3. Estructura de tabla para `recetas`
-- Relaciona cada producto con los ingredientes necesarios por unidad
--
CREATE TABLE `recetas` (
  `id` int(11) NOT NULL,
  `producto_id` int(11) NOT NULL,
  `ingrediente_id` int(11) NOT NULL,
  `cantidad_requerida` decimal(10,2) NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para `recetas`
--
INSERT INTO `recetas` (`id`, `producto_id`, `ingrediente_id`, `cantidad_requerida`) VALUES
(1, 1, 1, 60.00),   -- Marraqueta: 60 g Harina
(2, 1, 2, 2.00),    -- Marraqueta: 2 g Levadura
(3, 1, 3, 1.50),    -- Marraqueta: 1.5 g Sal
(4, 2, 1, 350.00),  -- Pan de Molde: 350 g Harina
(5, 2, 2, 10.00),   -- Pan de Molde: 10 g Levadura
(6, 2, 4, 20.00),   -- Pan de Molde: 20 g Azúcar
(7, 2, 5, 30.00),   -- Pan de Molde: 30 g Mantequilla
(8, 3, 1, 70.00),   -- Empanada de Queso: 70 g Harina
(9, 3, 5, 20.00),   -- Empanada de Queso: 20 g Mantequilla
(10, 3, 6, 50.00);  -- Empanada de Queso: 50 g Queso

-- --------------------------------------------------------

--
-- 4. Estructura de tabla para `lotes_produccion`
-- Registra cada lote fabricado con cantidad, fecha, responsable y estado
--
CREATE TABLE `lotes_produccion` (
  `id` int(11) NOT NULL,
  `producto_id` int(11) NOT NULL,
  `cantidad_producida` int(11) NOT NULL,
  `fecha_produccion` datetime DEFAULT current_timestamp(),
  `responsable` varchar(100) NOT NULL,
  `estado` enum('en_proceso','finalizado','cancelado') DEFAULT 'finalizado'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para `lotes_produccion`
--
INSERT INTO `lotes_produccion` (`id`, `producto_id`, `cantidad_producida`, `fecha_produccion`, `responsable`, `estado`) VALUES
(1, 1, 100, '2026-11-24 06:00:00', 'Juan Mamani', 'finalizado'),
(2, 2, 20,  '2026-11-24 08:30:00', 'María Quispe', 'finalizado'),
(3, 3, 50,  '2026-11-25 07:15:00', 'Carlos López', 'finalizado');

-- --------------------------------------------------------

--
-- 5. Estructura de tabla para `consumo_ingredientes`
-- Registra el consumo real de ingredientes por cada lote producido
--
CREATE TABLE `consumo_ingredientes` (
  `id` int(11) NOT NULL,
  `lote_id` int(11) NOT NULL,
  `ingrediente_id` int(11) NOT NULL,
  `cantidad_usada` decimal(10,2) NOT NULL,
  `fecha_registro` datetime DEFAULT current_timestamp()
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

--
-- Volcado de datos para `consumo_ingredientes`
--
INSERT INTO `consumo_ingredientes` (`id`, `lote_id`, `ingrediente_id`, `cantidad_usada`, `fecha_registro`) VALUES
(1, 1, 1, 6000.00, '2026-11-24 06:00:00'),
(2, 1, 2, 200.00,  '2026-11-24 06:00:00'),
(3, 1, 3, 150.00,  '2026-11-24 06:00:00'),
(4, 2, 1, 7000.00, '2026-11-24 08:30:00'),
(5, 2, 2, 200.00,  '2026-11-24 08:30:00'),
(6, 2, 4, 400.00,  '2026-11-24 08:30:00'),
(7, 2, 5, 600.00,  '2026-11-24 08:30:00'),
(8, 3, 1, 3500.00, '2026-11-25 07:15:00'),
(9, 3, 5, 1000.00, '2026-11-25 07:15:00'),
(10, 3, 6, 2500.00, '2026-11-25 07:15:00');

-- --------------------------------------------------------
-- Índices para tablas volcadas
-- --------------------------------------------------------

ALTER TABLE `productos`
  ADD PRIMARY KEY (`id`);

ALTER TABLE `ingredientes`
  ADD PRIMARY KEY (`id`);

ALTER TABLE `recetas`
  ADD PRIMARY KEY (`id`),
  ADD UNIQUE KEY `uk_producto_ingrediente` (`producto_id`, `ingrediente_id`),
  ADD KEY `ingrediente_id` (`ingrediente_id`);

ALTER TABLE `lotes_produccion`
  ADD PRIMARY KEY (`id`),
  ADD KEY `producto_id` (`producto_id`);

ALTER TABLE `consumo_ingredientes`
  ADD PRIMARY KEY (`id`),
  ADD KEY `lote_id` (`lote_id`),
  ADD KEY `ingrediente_id` (`ingrediente_id`);

-- --------------------------------------------------------
-- AUTO_INCREMENT de las tablas volcadas
-- --------------------------------------------------------

ALTER TABLE `productos`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

ALTER TABLE `ingredientes`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=7;

ALTER TABLE `recetas`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

ALTER TABLE `lotes_produccion`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=4;

ALTER TABLE `consumo_ingredientes`
  MODIFY `id` int(11) NOT NULL AUTO_INCREMENT, AUTO_INCREMENT=11;

-- --------------------------------------------------------
-- Restricciones (Llaves Foráneas / FK)
-- --------------------------------------------------------

ALTER TABLE `recetas`
  ADD CONSTRAINT `recetas_ibfk_1` FOREIGN KEY (`producto_id`) REFERENCES `productos` (`id`),
  ADD CONSTRAINT `recetas_ibfk_2` FOREIGN KEY (`ingrediente_id`) REFERENCES `ingredientes` (`id`);

ALTER TABLE `lotes_produccion`
  ADD CONSTRAINT `lotes_produccion_ibfk_1` FOREIGN KEY (`producto_id`) REFERENCES `productos` (`id`);

ALTER TABLE `consumo_ingredientes`
  ADD CONSTRAINT `consumo_ingredientes_ibfk_1` FOREIGN KEY (`lote_id`) REFERENCES `lotes_produccion` (`id`),
  ADD CONSTRAINT `consumo_ingredientes_ibfk_2` FOREIGN KEY (`ingrediente_id`) REFERENCES `ingredientes` (`id`);

-- --------------------------------------------------------
-- 6. Estructura de tabla para `usuarios` (Autenticación JWT y Roles)
-- --------------------------------------------------------

CREATE TABLE IF NOT EXISTS `usuarios` (
  `id` int(11) NOT NULL AUTO_INCREMENT,
  `nombre` varchar(100) NOT NULL,
  `username` varchar(50) NOT NULL,
  `password_hash` varchar(255) NOT NULL,
  `rol` enum('admin','panadero') NOT NULL DEFAULT 'panadero',
  `fecha_creacion` datetime DEFAULT current_timestamp(),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uk_usuarios_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci;

-- Usuarios iniciales de prueba (admin/admin123 y panadero/panadero123)
INSERT INTO `usuarios` (`id`, `nombre`, `username`, `password_hash`, `rol`) VALUES
(1, 'Administrador General', 'admin', 'pbkdf2:sha256:1000000$ww85zWeHDMwepPa2$2566a27580996035c3e7ef9285989fb23698dae2c1c7ba399b59f4e95a52604f', 'admin'),
(2, 'Juan Mamani (Panadero)', 'panadero', 'pbkdf2:sha256:1000000$FNjmZJwlJ1nMkoeo$ea2f01a58811a9f32b26db4cdff52e75ab20d594024e7118f13dabbe458ff16d', 'panadero');

COMMIT;

/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;