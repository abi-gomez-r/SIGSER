-- SIGSER - Esquema inicial (MySQL 8 / InnoDB)
-- Cubre los módulos del MVP: roles, estudiantes, empresas, proyectos,
-- solicitudes/asignaciones, documentos PDF, control de horas y formatos oficiales.

CREATE DATABASE IF NOT EXISTS sigser CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE sigser;

-- ============ MÓDULO 1: Autenticación y roles ============
CREATE TABLE roles (
  id_rol TINYINT PRIMARY KEY AUTO_INCREMENT,
  nombre VARCHAR(30) NOT NULL UNIQUE   -- estudiante, asesor, coordinador, administrador, empresa
);

CREATE TABLE usuarios (
  id_usuario INT PRIMARY KEY AUTO_INCREMENT,
  id_rol TINYINT NOT NULL,
  correo VARCHAR(120) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,            -- nunca guardar contraseñas en texto plano
  nombre VARCHAR(120) NOT NULL,
  activo BOOLEAN NOT NULL DEFAULT TRUE,
  creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_rol) REFERENCES roles(id_rol)
);

-- ============ MÓDULO 2: Estudiantes, empresas y proyectos ============
CREATE TABLE estudiantes (
  id_estudiante INT PRIMARY KEY AUTO_INCREMENT,
  id_usuario INT NOT NULL UNIQUE,
  num_control CHAR(8) NOT NULL UNIQUE,
  carrera VARCHAR(80) NOT NULL,
  semestre TINYINT NOT NULL,
  telefono VARCHAR(20),
  FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

CREATE TABLE empresas (
  id_empresa INT PRIMARY KEY AUTO_INCREMENT,
  id_usuario INT UNIQUE,                          -- cuenta para el rol "empresa" (CR-001)
  razon_social VARCHAR(150) NOT NULL,
  rfc VARCHAR(13),
  giro VARCHAR(100),
  responsable VARCHAR(120),
  correo_contacto VARCHAR(120),
  telefono VARCHAR(20),
  direccion VARCHAR(200),
  FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

CREATE TABLE proyectos (
  id_proyecto INT PRIMARY KEY AUTO_INCREMENT,
  id_empresa INT NOT NULL,
  tipo ENUM('servicio_social','residencia') NOT NULL,
  titulo VARCHAR(150) NOT NULL,
  descripcion TEXT,
  cupo TINYINT NOT NULL DEFAULT 1,
  horas_requeridas SMALLINT NOT NULL,             -- p.ej. 480 servicio social, 500 residencia
  estado ENUM('abierto','cerrado') NOT NULL DEFAULT 'abierto',
  FOREIGN KEY (id_empresa) REFERENCES empresas(id_empresa)
);

-- ============ MÓDULO 3: Solicitudes y asignación ============
CREATE TABLE solicitudes (
  id_solicitud INT PRIMARY KEY AUTO_INCREMENT,
  id_estudiante INT NOT NULL,
  id_proyecto INT NOT NULL,
  estado ENUM('enviada','en_revision','aprobada','rechazada','cancelada') NOT NULL DEFAULT 'enviada',
  fecha_solicitud TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  id_revisor INT,                                 -- coordinador que resuelve
  FOREIGN KEY (id_estudiante) REFERENCES estudiantes(id_estudiante),
  FOREIGN KEY (id_proyecto) REFERENCES proyectos(id_proyecto),
  FOREIGN KEY (id_revisor) REFERENCES usuarios(id_usuario),
  UNIQUE (id_estudiante, id_proyecto)
);

CREATE TABLE asignaciones (
  id_asignacion INT PRIMARY KEY AUTO_INCREMENT,
  id_solicitud INT NOT NULL UNIQUE,
  id_estudiante INT NOT NULL,
  id_proyecto INT NOT NULL,
  id_asesor INT,
  fecha_inicio DATE,
  fecha_fin DATE,
  estado ENUM('activa','concluida','cancelada') NOT NULL DEFAULT 'activa',
  -- Columna generada: solo una asignación ACTIVA por estudiante (caso de defecto crítico del plan de calidad)
  activa_unica INT GENERATED ALWAYS AS (IF(estado = 'activa', id_estudiante, NULL)) STORED,
  UNIQUE (activa_unica),
  FOREIGN KEY (id_solicitud) REFERENCES solicitudes(id_solicitud),
  FOREIGN KEY (id_estudiante) REFERENCES estudiantes(id_estudiante),
  FOREIGN KEY (id_proyecto) REFERENCES proyectos(id_proyecto),
  FOREIGN KEY (id_asesor) REFERENCES usuarios(id_usuario)
);

CREATE TABLE historial_estados (
  id_historial INT PRIMARY KEY AUTO_INCREMENT,
  id_solicitud INT NOT NULL,
  estado_anterior VARCHAR(20),
  estado_nuevo VARCHAR(20) NOT NULL,
  id_usuario INT NOT NULL,
  fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_solicitud) REFERENCES solicitudes(id_solicitud),
  FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- ============ MÓDULO 4: Documentos PDF y observaciones ============
CREATE TABLE documentos (
  id_documento INT PRIMARY KEY AUTO_INCREMENT,
  id_solicitud INT NOT NULL,
  tipo VARCHAR(50) NOT NULL,                      -- carta_presentacion, plan_trabajo, reporte, etc.
  nombre_archivo VARCHAR(200) NOT NULL,
  ruta VARCHAR(300) NOT NULL,
  tamano_kb INT NOT NULL,
  estado ENUM('pendiente','aceptado','rechazado') NOT NULL DEFAULT 'pendiente',
  subido_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_solicitud) REFERENCES solicitudes(id_solicitud)
);

CREATE TABLE observaciones (
  id_observacion INT PRIMARY KEY AUTO_INCREMENT,
  id_solicitud INT NOT NULL,
  id_documento INT,
  id_usuario INT NOT NULL,
  texto TEXT NOT NULL,
  fecha TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_solicitud) REFERENCES solicitudes(id_solicitud),
  FOREIGN KEY (id_documento) REFERENCES documentos(id_documento),
  FOREIGN KEY (id_usuario) REFERENCES usuarios(id_usuario)
);

-- ============ MÓDULO 5: Control de horas ============
CREATE TABLE bitacora_horas (
  id_registro INT PRIMARY KEY AUTO_INCREMENT,
  id_asignacion INT NOT NULL,
  fecha DATE NOT NULL,
  horas DECIMAL(4,1) NOT NULL CHECK (horas > 0 AND horas <= 12),
  actividad VARCHAR(300) NOT NULL,
  estado ENUM('pendiente','validada','rechazada') NOT NULL DEFAULT 'pendiente',
  id_validador INT,
  FOREIGN KEY (id_asignacion) REFERENCES asignaciones(id_asignacion),
  FOREIGN KEY (id_validador) REFERENCES usuarios(id_usuario)
);

-- Contador automatizado: horas validadas vs. requeridas por asignación
CREATE VIEW v_avance_horas AS
SELECT a.id_asignacion, a.id_estudiante, p.horas_requeridas,
       COALESCE(SUM(CASE WHEN b.estado = 'validada' THEN b.horas END), 0) AS horas_acumuladas,
       ROUND(COALESCE(SUM(CASE WHEN b.estado = 'validada' THEN b.horas END), 0)
             / p.horas_requeridas * 100, 1) AS porcentaje
FROM asignaciones a
JOIN proyectos p ON p.id_proyecto = a.id_proyecto
LEFT JOIN bitacora_horas b ON b.id_asignacion = a.id_asignacion
GROUP BY a.id_asignacion, a.id_estudiante, p.horas_requeridas;

-- ============ MÓDULO 6: Formatos oficiales ============
CREATE TABLE formatos_emitidos (
  id_formato INT PRIMARY KEY AUTO_INCREMENT,
  id_asignacion INT NOT NULL,
  tipo VARCHAR(60) NOT NULL,                      -- carta_aceptacion, constancia_liberacion, etc.
  id_coordinador INT NOT NULL,
  ruta_pdf VARCHAR(300),
  emitido_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (id_asignacion) REFERENCES asignaciones(id_asignacion),
  FOREIGN KEY (id_coordinador) REFERENCES usuarios(id_usuario)
);

-- Datos semilla
INSERT INTO roles (nombre) VALUES ('estudiante'),('asesor'),('coordinador'),('administrador'),('empresa');
