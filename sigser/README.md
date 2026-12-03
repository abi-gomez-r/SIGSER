# SIGSER — Sistema Integral de Gestión de Servicio Social y Residencias Profesionales

Aplicación web (Flask + MySQL 8) para el Instituto Tecnológico de San Juan del Río.

**Estado:** Incrementos 0 (preparación), 1 (autenticación y usuarios) y 2 (postulaciones, modalidades, reportes de avance e interfaz) implementados, pendientes de revisión. Control de horas y formatos oficiales quedan para una siguiente etapa (`docs/09_Seguimiento/solicitudes_de_cambio.md`). Módulos 1 y 2 integrados desde el código previo; **ningún requisito está marcado como completado** (ver `docs/04_Diseno/matriz_trazabilidad_rf.csv`).

## Requisitos
- Python 3.10 o superior (probado con 3.12)
- MySQL 8 y su cliente (`mysqldump` en el PATH, necesario para respaldos y migraciones)
- Git y Visual Studio Code

## Instalación
```powershell
# 1. Entorno virtual y dependencias (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt     # incluye pytest; en producción: requirements.txt
# En Linux/macOS: source .venv/bin/activate

# 2. Configuración (NUNCA subas .env a Git)
copy .env.example .env      # Linux/macOS: cp .env.example .env
# Edita .env: SECRET_KEY larga y aleatoria, DB_USER, DB_PASSWORD, DB_NAME
```

**3. Base de datos.** Si todavía no existe, crea la base y carga el esquema:
```sql
-- como administrador de MySQL
CREATE USER 'sigser_app'@'localhost' IDENTIFIED BY 'TU_CONTRASEÑA';
-- luego, desde la terminal:  mysql -u root -p < sql/sigser_schema.sql
GRANT ALL ON sigser.* TO 'sigser_app'@'localhost';
```
Si ya la tienes con el esquema cargado, no repitas este paso.

```powershell
# 4. Verifica la conexión
python scripts/verificar_conexion.py

# 5. Migraciones: 001 (usuarios) y 002 (reportes de avance). Primero simula; --aplicar hace un respaldo y luego aplica
python scripts/migrar.py
python scripts/migrar.py --aplicar

# 6. Cuentas de personal (pide la contraseña en pantalla)
#    Roles: administrador, personal_administrativo, coordinador, jefe_carrera, empresa
python scripts/crear_usuario.py correo@dominio.mx "Nombre Completo" administrador
#    Los estudiantes los registra el personal administrativo desde el sistema

# 7. Ejecutar (desarrollo: pon FLASK_DEBUG=1 en .env)
python run.py          # http://127.0.0.1:5000
```

## Pruebas
```powershell
# Sin base de datos
python -m pytest

# Con MySQL: SOLO contra una base de pruebas cuyo nombre termine en _test
$env:SIGSER_PRUEBAS_BD="1"; $env:DB_NAME="sigser_test"
python -m pytest
```
Para crear `sigser_test`: carga `sql/sigser_schema.sql` cambiando `sigser` por `sigser_test`, otorga permisos a tu usuario y aplica las migraciones con `DB_NAME=sigser_test python scripts/migrar.py --aplicar`.

## Respaldos
`python scripts/respaldar_bd.py` crea un `.sql` en `respaldos/` (ignorado por Git: contiene datos personales).

## Estructura
```
app/rutas/       presentación: rutas y formularios (un blueprint por módulo)
app/servicios/   lógica de negocio: permisos, validaciones, seguridad
app/datos/       acceso a MySQL (usuarios, estudiantes), migraciones y respaldos
app/templates/   plantillas Jinja2          app/static/   css, js (Bootstrap 5.3.3 local en vendor/)
almacenamiento/  documentos PDF privados (fuera de static y de Git)
migraciones/     NNN_descripcion.sql        sql/          esquema base original
scripts/         operación (conexión, migrar, respaldar, crear usuario)
tests/           pruebas                    docs/         01_Inicio ... 09_Seguimiento
```
Detalle en `docs/05_Construccion/arquitectura.md`.

## Logo institucional
Coloca el archivo **oficial** en `app/static/img/` con el nombre `logo_itsjr.png` (también se acepta `.svg`, `.jpg`, `.jpeg` o `.webp`). Aparece en la esquina superior izquierda y en el inicio de sesión sin tocar código. Mientras no exista se muestra el marcador de texto «ITSJR».

## Secciones del sistema
- **Servicio social** y **Residencias profesionales**: proyectos y postulaciones, y reportes de avance en PDF.
- **Gestión**: estudiantes, empresas, proyectos y cuentas, según el rol. El menú lateral muestra solo lo permitido; los permisos se verifican siempre en el servidor.
- Los reportes se guardan en `almacenamiento/` (privado, fuera de Git): solo PDF de hasta 5 MB (`REPORTE_MAX_MB`).

## Quién entra y con qué
- Estudiantes: número de control (8 dígitos). Personal y empresas: correo o nombre de usuario.
- Cuentas nuevas o con contraseña restablecida deben cambiarla en el primer acceso.
- 5 intentos fallidos bloquean la cuenta 15 minutos (`LOGIN_MAX_INTENTOS`, `LOGIN_MINUTOS_BLOQUEO`).
- Permisos por rol (provisionales): `docs/04_Diseno/matriz_permisos.md`. Bitácora: `logs/sigser.log`.

## Control de versiones
GitFlow con Pull Request revisado por otra integrante, Conventional Commits y SemVer. Ver `docs/02_Planeacion/estrategia_de_ramas.md`.

## Seguridad básica
No subas `.env`, respaldos ni documentos. Usa datos ficticios en desarrollo y pruebas. Activa `SESSION_COOKIE_SECURE=1` al servir por HTTPS y deja `FLASK_DEBUG=0` fuera de desarrollo.

### Incremento 3: proceso secuencial
La migración `003_proceso_secuencial_y_horas.sql` agrega NSS y validación de seguro facultativo, fija las horas oficiales (500 Servicio Social y 600 Residencias) y crea una vista de avance por asignación. Residencias solo permite postulación cuando existe una asignación de Servicio Social concluida con al menos 500 horas validadas y el seguro facultativo está marcado como vigente.

Para aplicar: ejecutar `python scripts/migrar.py` desde el entorno virtual configurado. El script genera respaldo antes de aplicar migraciones pendientes. Capturar/validar el total de créditos y el estado del seguro facultativo en la ficha del estudiante antes de habilitar postulaciones.

### Incremento 5 — Postulaciones recibidas por empresa
Inicia sesión con un usuario de rol `empresa`, completa el perfil empresarial y abre **Mi cuenta → Postulaciones recibidas**. La pantalla muestra candidatos únicamente de los proyectos vinculados a esa empresa. La aprobación/rechazo permanece bajo responsabilidad del coordinador institucional.
