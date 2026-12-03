# Changelog

Formato: [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/). El versionado semántico (SemVer) y las etiquetas de versión se definirán con el equipo al crear el repositorio.

## [Sin publicar]

## [1.0.1] - 2026-12-03

VersiÃ³n final para entrega acadÃ©mica.

### Incluido
- OrganizaciÃ³n del repositorio y documentaciÃ³n por fases del checklist.
- CorrecciÃ³n de descarga segura de reportes PDF.
- Escudo institucional visible en la barra superior.
- Ramas GitFlow y etiqueta de versiÃ³n final.

### Corregido
- Descarga de reportes: se normalizan rutas guardadas con separadores de Windows o POSIX y se controla la ausencia del archivo para evitar errores internos.

### Pendiente de recurso institucional
- La interfaz ya busca `app/static/img/logo_itsjr.png` (o `.svg`, `.jpg`, `.jpeg`, `.webp`) en la esquina superior izquierda. Falta incorporar el archivo oficial del escudo.

### Agregado (Incremento 2: postulaciones, modalidades, reportes e interfaz)
- Secciones separadas de **Servicio social** y **Residencias profesionales** (`/servicio-social/` y `/residencias/`).
- El estudiante ve los proyectos abiertos de cada modalidad, se **postula** y sigue el estado de sus postulaciones; puede cancelarlas mientras estén enviadas o en revisión (RF-12 a RF-14).
- El coordinador pone en revisión, aprueba o rechaza (con motivo obligatorio); al aprobar se crea la asignación respetando el cupo y la regla de una asignación activa. Jefe de carrera y personal administrativo consultan (RF-13, RF-15, RF-16).
- Historial de estados y observaciones de cada postulación.
- **Reportes de avance en PDF** de servicio social y residencias: el estudiante los sube a su asignación activa; coordinador y personal administrativo los aceptan o rechazan con observación. Validación del contenido del PDF, almacenamiento privado con nombre aleatorio y descarga solo con permisos.
- **Interfaz renovada:** barra superior con el espacio del logo en la esquina superior izquierda, menú lateral por rol (se despliega en móvil), paneles con tarjetas de resumen, estados con color y pantalla de inicio de sesión institucional. Bootstrap e iconos se sirven localmente.
- Cabeceras de seguridad (`nosniff`, `X-Frame-Options`, `Referrer-Policy`) y páginas de error 403, 404 y 413.
- Migración `002_reportes_de_avance.sql`, `docs/06_Pruebas/resultados_incremento2.md` y `docs/09_Seguimiento/solicitudes_de_cambio.md` (SC-01).
- 32 pruebas nuevas (85 en total) y una vigilancia que falla si alguna prueba provoca un error 500.

### Cambiado (Incremento 2)
- Los enlaces del menú dependen del rol (`app/servicios/menu.py`); el panel de inicio muestra tarjetas con cifras reales.
- `registrar_evento` recibe el nombre del evento solo como argumento posicional (corrige el error 500 H-22).
- **Alcance:** se adelantan postulaciones y reportes y se **posponen** control de horas, formatos oficiales y propuestas de estudiantes (SC-01).

### Agregado (Incremento 1: autenticación y usuarios)
- Inicio de sesión con número de control, nombre de usuario o correo (RF-02).
- Gestión de cuentas por el administrador técnico: alta, edición, activar o desactivar y restablecer contraseña (RF-03).
- Roles `personal_administrativo` y `jefe_carrera`; el rol `asesor` se conserva pero no se asigna (Fase 3).
- Créditos y asesores (interno y externo) en la ficha del estudiante, capturados por personal administrativo (RF-01).
- Ficha de solo lectura para coordinador y jefe de carrera, y perfil propio del estudiante con edición de teléfono (RF-04).
- Contraseña temporal con cambio obligatorio, cambio de contraseña propio y bloqueo de cuenta tras 5 intentos fallidos durante 15 minutos.
- Verificación de la cuenta en cada petición: desactivar una cuenta o cambiar su rol surte efecto de inmediato.
- Bitácora de eventos y errores en `logs/sigser.log`, sin contraseñas.
- Migración `001_usuarios_roles_y_perfil.sql`, `docs/04_Diseno/matriz_permisos.md` y `docs/06_Pruebas/resultados_incremento1.md`.
- 31 pruebas nuevas (53 en total).

### Cambiado (Incremento 1)
- El administrador técnico ya **no** consulta ni edita datos académicos de estudiantes; esa función es del personal administrativo.
- `/admin/usuarios` pasó de `auth.py` al nuevo `app/rutas/usuarios.py`.
- `crear_usuario.py` solo crea roles de personal, valida los datos y acepta un nombre de usuario opcional.
- `empresas.py` y `proyectos.py`: se agregó `personal_administrativo` a la lista de roles de gestión (excepción autorizada).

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

## Incremento 3 — proceso secuencial y horas oficiales
- Se establece Servicio Social como requisito previo obligatorio para Residencias Profesionales.
- La elegibilidad de Servicio Social valida un mínimo de 175 créditos.
- La elegibilidad de Residencias valida Servicio Social concluido con al menos 500 horas validadas y seguro facultativo vigente.
- Se fijan 500 horas para Servicio Social y 600 para Residencias desde la capa de aplicación y triggers de MySQL.
- Se incorpora una vista de resumen de horas por asignación y modalidad.
- El panel del estudiante muestra los requisitos pendientes antes de permitir postularse.

## Incremento 5 — Consulta empresarial de postulaciones
- Se agrega la opción «Postulaciones recibidas» al menú del rol empresa.
- La consulta muestra únicamente candidatos a proyectos pertenecientes a la empresa autenticada.
- Se incorpora filtro por estado de postulación.
- La empresa tiene acceso de solo lectura; las decisiones siguen reservadas al coordinador.
