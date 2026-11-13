# SIGSER — Sistema Integral de Gestión de Servicio Social y Residencias Profesionales

Aplicación web (Flask + MySQL 8) para el Instituto Tecnológico de San Juan del Río.

**Estado:** Incremento 0 (preparación) terminado, pendiente de revisión. Módulos 1 y 2 integrados desde el código previo; **ningún requisito está marcado como completado** (ver `docs/04_Diseno/matriz_trazabilidad_rf.csv`).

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

# 5. Migraciones (primero simula; --aplicar hace un respaldo y luego aplica)
python scripts/migrar.py
python scripts/migrar.py --aplicar

# 6. Primer usuario (pide la contraseña en pantalla)
python scripts/crear_usuario.py correo@dominio.mx "Nombre Completo" administrador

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
Para crear `sigser_test`: carga `sql/sigser_schema.sql` cambiando `sigser` por `sigser_test` y otorga permisos a tu usuario.

## Respaldos
`python scripts/respaldar_bd.py` crea un `.sql` en `respaldos/` (ignorado por Git: contiene datos personales).

## Estructura
```
app/rutas/       presentación: rutas y formularios (un blueprint por módulo)
app/servicios/   lógica de negocio: permisos, validaciones, seguridad
app/datos/       acceso a MySQL, migraciones y respaldos
app/templates/   plantillas Jinja2          app/static/   css, js (Bootstrap 5.3.3 local en vendor/)
almacenamiento/  documentos PDF privados (fuera de static y de Git)
migraciones/     NNN_descripcion.sql        sql/          esquema base original
scripts/         operación (conexión, migrar, respaldar, crear usuario)
tests/           pruebas                    docs/         01_Inicio ... 09_Seguimiento
```
Detalle en `docs/05_Construccion/arquitectura.md`.

## Control de versiones
GitFlow con Pull Request revisado por otra integrante, Conventional Commits y SemVer. Ver `docs/02_Planeacion/estrategia_de_ramas.md`.

## Seguridad básica
No subas `.env`, respaldos ni documentos. Usa datos ficticios en desarrollo y pruebas. Activa `SESSION_COOKIE_SECURE=1` al servir por HTTPS y deja `FLASK_DEBUG=0` fuera de desarrollo.
