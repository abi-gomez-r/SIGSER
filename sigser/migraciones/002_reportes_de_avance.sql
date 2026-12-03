-- 002_reportes_de_avance (Incremento 2: postulaciones y reportes de avance en PDF)
-- Cambio aditivo en la tabla documentos (ya existente): título del reporte y datos de la revisión.
-- Las postulaciones usan las tablas que ya existen (solicitudes, asignaciones, historial_estados, observaciones).
ALTER TABLE documentos
  ADD COLUMN titulo VARCHAR(120) NULL AFTER tipo,
  ADD COLUMN id_revisor INT NULL,
  ADD COLUMN revisado_en DATETIME NULL,
  ADD CONSTRAINT fk_documentos_revisor FOREIGN KEY (id_revisor) REFERENCES usuarios(id_usuario);
