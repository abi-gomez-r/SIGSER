-- 001_usuarios_roles_y_perfil (Incremento 1: RF-01, RF-02, RF-03, RF-04)
-- Cambios aditivos: no borra tablas, columnas ni datos. Se aplica con respaldo previo (scripts/migrar.py).

-- RF-02: identificador alternativo; seguridad de acceso (límite de intentos y contraseña temporal)
ALTER TABLE usuarios
  ADD COLUMN nombre_usuario VARCHAR(80) NULL AFTER correo,
  ADD COLUMN debe_cambiar_password BOOLEAN NOT NULL DEFAULT FALSE,
  ADD COLUMN intentos_fallidos TINYINT UNSIGNED NOT NULL DEFAULT 0,
  ADD COLUMN bloqueado_hasta DATETIME NULL,
  ADD UNIQUE KEY uq_usuarios_nombre_usuario (nombre_usuario);

-- RF-01: créditos y asesores del estudiante (datos institucionales por validar)
ALTER TABLE estudiantes
  ADD COLUMN total_creditos SMALLINT UNSIGNED NULL,
  ADD COLUMN asesor_interno VARCHAR(120) NULL,
  ADD COLUMN asesor_externo VARCHAR(120) NULL;

-- Roles nuevos de la Fase 4. 'asesor' se conserva (no se borra) pero no se asigna a cuentas.
INSERT IGNORE INTO roles (nombre) VALUES ('personal_administrativo'), ('jefe_carrera');
