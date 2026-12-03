-- Incremento 3: reglas institucionales de elegibilidad y proceso secuencial.
-- Ejecutar mediante scripts/migrar.py (genera respaldo antes de aplicar).
ALTER TABLE estudiantes
  ADD COLUMN nss VARCHAR(20) NULL,
  ADD COLUMN seguro_facultativo_vigente BOOLEAN NOT NULL DEFAULT FALSE;

-- Normaliza proyectos existentes a los requisitos definidos para SIGSER.
UPDATE proyectos SET horas_requeridas = CASE
  WHEN tipo = 'servicio_social' THEN 500
  WHEN tipo = 'residencia' THEN 600 END;

-- Impide que altas o modificaciones futuras alteren las horas oficiales.
CREATE TRIGGER trg_proyectos_horas_insert BEFORE INSERT ON proyectos
FOR EACH ROW SET NEW.horas_requeridas = CASE
  WHEN NEW.tipo = 'servicio_social' THEN 500 ELSE 600 END;
-- @@
CREATE TRIGGER trg_proyectos_horas_update BEFORE UPDATE ON proyectos
FOR EACH ROW SET NEW.horas_requeridas = CASE
  WHEN NEW.tipo = 'servicio_social' THEN 500 ELSE 600 END;
-- @@
CREATE VIEW v_resumen_modalidad_estudiante AS
SELECT a.id_estudiante, p.tipo, a.id_asignacion, a.estado AS estado_asignacion,
       p.horas_requeridas,
       COALESCE(SUM(CASE WHEN b.estado='validada' THEN b.horas ELSE 0 END),0) AS horas_validadas,
       ROUND(COALESCE(SUM(CASE WHEN b.estado='validada' THEN b.horas ELSE 0 END),0)
         / p.horas_requeridas * 100,1) AS porcentaje
FROM asignaciones a
JOIN proyectos p ON p.id_proyecto=a.id_proyecto
LEFT JOIN bitacora_horas b ON b.id_asignacion=a.id_asignacion
GROUP BY a.id_estudiante,p.tipo,a.id_asignacion,a.estado,p.horas_requeridas;
