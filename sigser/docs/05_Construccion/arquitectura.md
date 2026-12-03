# Arquitectura (Incremento 0)

Cliente-servidor de tres capas, según la Fase 4 (sección 3).

| Capa | Carpeta | Responsabilidad | Estado |
|---|---|---|---|
| Presentación | `app/rutas`, `app/templates`, `app/static` | Rutas, formularios, plantillas | `auth`, `usuarios`, `estudiantes`, `empresas`, `proyectos`, `modalidades`, `reportes` |
| Lógica de negocio | `app/servicios` | Permisos, validaciones, seguridad, bitácora | `permisos.py`, `usuarios.py`, `solicitudes.py`, `reportes.py`, `menu.py`, `panel.py`, `modalidades.py`, `validacion.py`, `seguridad.py`, `registro.py` |
| Datos | `app/datos` | Conexión, consultas, migraciones, respaldos | `db.py`, `usuarios.py`, `estudiantes.py`, `solicitudes.py`, `reportes.py`, `panel.py`, `migraciones.py`, `respaldo.py` |

**Deuda conocida:** las rutas de `empresas` y `proyectos`, y las altas y ediciones de `estudiantes`, todavía contienen sus consultas SQL y reglas (cuentas, login y fichas ya usan `app/datos`). Se separarán módulo por módulo al intervenirlos (Incrementos 1 a 3), para no mezclar una reestructuración grande con cambios de comportamiento.

**Flujo de una petición:** navegador → ruta (blueprint) → decorador de permisos → validación → consulta parametrizada → plantilla Jinja2.

**Configuración:** variables de entorno (`.env`), leídas en `app/config.py`. La app no arranca sin `SECRET_KEY` y `DB_USER`.

**Migraciones:** `migraciones/NNN_descripcion.sql`, registradas en `schema_migraciones`. `scripts/migrar.py --aplicar` siempre hace un respaldo antes. Para triggers o procedimientos, separar sentencias con una línea `-- @@`.

**Control de acceso (Incremento 1):** `roles_required` revisa en este orden: sesión, rol de la sesión (403 sin consultar la base), estado vigente de la cuenta y rol en la base, y cambio de contraseña pendiente. El control por registro propio (el estudiante solo ve su ficha) se hace dentro de cada ruta.

**Bitácora:** `app/servicios/registro.py` escribe `logs/sigser.log` (rotación a 1 MB, 5 copias). No registra contraseñas ni el texto escrito como identificador en un login fallido.

**Postulaciones (Incremento 2):** `app/datos/solicitudes.py` cambia el estado en una sola transacción y, al aprobar, bloquea el proyecto (`SELECT ... FOR UPDATE`), revisa el cupo, revisa que el estudiante no tenga otra asignación activa y crea la asignación. El índice único `activa_unica` de la base es la última barrera. Cada cambio queda en `historial_estados`.

**Reportes de avance:** `app/servicios/reportes.py` valida el contenido (cabecera `%PDF-`, lectura con `pypdf`, sin contraseña, tamaño máximo) y guarda con nombre aleatorio en `almacenamiento/reportes/<solicitud>/`. La descarga pasa por una ruta con permisos y comprueba que el archivo esté dentro de la carpeta privada.

**Interfaz:** `app/templates/base.html` (barra superior con logo, menú lateral y pie), `app/static/css/sigser.css` (paleta en variables `:root`) y Bootstrap e iconos locales en `app/static/vendor/`.
