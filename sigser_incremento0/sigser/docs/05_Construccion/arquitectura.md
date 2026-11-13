# Arquitectura (Incremento 0)

Cliente-servidor de tres capas, según la Fase 4 (sección 3).

| Capa | Carpeta | Responsabilidad | Estado |
|---|---|---|---|
| Presentación | `app/rutas`, `app/templates`, `app/static` | Rutas, formularios, plantillas | Rutas de los módulos 1 y 2 |
| Lógica de negocio | `app/servicios` | Permisos, validaciones, seguridad | `permisos.py`, `validacion.py`, `seguridad.py` |
| Datos | `app/datos` | Conexión, consultas, migraciones, respaldos | `db.py`, `migraciones.py`, `respaldo.py` |

**Deuda conocida:** las rutas de `auth`, `empresas`, `estudiantes` y `proyectos` todavía contienen sus consultas SQL y reglas. Se separarán módulo por módulo al intervenirlos (Incrementos 1 a 3), para no mezclar una reestructuración grande con cambios de comportamiento.

**Flujo de una petición:** navegador → ruta (blueprint) → decorador de permisos → validación → consulta parametrizada → plantilla Jinja2.

**Configuración:** variables de entorno (`.env`), leídas en `app/config.py`. La app no arranca sin `SECRET_KEY` y `DB_USER`.

**Migraciones:** `migraciones/NNN_descripcion.sql`, registradas en `schema_migraciones`. `scripts/migrar.py --aplicar` siempre hace un respaldo antes. Para triggers o procedimientos, separar sentencias con una línea `-- @@`.
