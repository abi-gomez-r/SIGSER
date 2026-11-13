# Changelog

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). El versionado semántico (SemVer) y las etiquetas de versión se definirán con el equipo al crear el repositorio.

## [Sin publicar]

### Agregado (Incremento 0)
- Estructura de tres capas: `app/rutas`, `app/servicios`, `app/datos`.
- Integración de los módulos 1 (autenticación) y 2 (estudiantes, empresas y proyectos); el módulo 2 no incluía `auth.py` ni `config.py`.
- `run.py`, `.env.example` (con `FLASK_DEBUG` y `SESSION_COOKIE_SECURE`) y `.gitignore` ampliado.
- Scripts: `verificar_conexion.py`, `respaldar_bd.py`, `migrar.py`.
- Migraciones numeradas con respaldo previo obligatorio; `000_linea_base.sql`.
- Pruebas (compatibles con `pytest` y `unittest`): 14 sin base de datos y 8 con MySQL.
- Dependencias autorizadas: `pypdf` y `reportlab` (se usarán en los Incrementos 3 y 5) y `pytest` (desarrollo, `requirements-dev.txt`).
- Estrategia de ramas GitFlow documentada en `docs/02_Planeacion/estrategia_de_ramas.md`.
- `README.md`, `docs/` con carpetas 01 a 09, matrices de trazabilidad RF y RNF, registro de errores y correcciones.

### Cambiado
- Bootstrap 5.3.3 se sirve desde `app/static/vendor/bootstrap/` en lugar del CDN (funciona sin internet).
- `debug` ya no está fijo en `True`: depende de `FLASK_DEBUG`.
- `SESSION_COOKIE_SECURE` se controla por variable de entorno.
- Los decoradores `login_required` y `roles_required` pasaron de `auth.py` a `app/servicios/permisos.py`; `hash_password` a `app/servicios/seguridad.py`. Sin cambio de lógica.
