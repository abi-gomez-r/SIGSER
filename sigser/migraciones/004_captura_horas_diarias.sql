-- Control de autoria de jornadas: el esquema existente ya tiene bitacora_horas.
ALTER TABLE bitacora_horas
  ADD COLUMN id_capturista INT NULL,
  ADD COLUMN origen ENUM('estudiante','empresa') NOT NULL DEFAULT 'estudiante',
  ADD CONSTRAINT fk_bitacora_capturista FOREIGN KEY (id_capturista) REFERENCES usuarios(id_usuario);
CREATE INDEX idx_bitacora_asignacion_fecha ON bitacora_horas (id_asignacion, fecha);
