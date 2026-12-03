# SIGSER — Control diario de horas (actualización sobre la versión estable)

Se agregó una bitácora diaria a los módulos existentes. **No se reemplaza la base de datos**.

## Cómo funciona

- **Estudiante:** menú **Control de horas → Bitácora diaria**. Elige su asignación activa, fecha, horas y actividad. La jornada queda **pendiente** hasta que la revise la empresa.
- **Empresa:** menú **Control de horas → Bitácora diaria**. En cada asignación de su empresa puede **validar/rechazar** registros pendientes del alumno o **registrar una jornada directamente**. Las jornadas capturadas por la empresa quedan validadas, con su cuenta identificada como capturista y validador.
- **Avance:** solo suma horas con estado `validada`. Rechazos no suman; pendientes son visibles por separado. La validación de horas preserva las reglas existentes de 500/600 horas definidas en `003_proceso_secuencial_y_horas.sql`.
- Máximo 12 horas por fecha y asignación entre registros no rechazados; no se permiten fechas futuras ni exceder las horas requeridas contando pendientes. Se requieren una asignación activa y una cuenta asociada al alumno o a la empresa correspondiente.

## Pasos de instalación (Windows / PowerShell)

1. **Respaldar primero** la carpeta actual de SIGSER y la base MySQL. No sobrescribir tu archivo `.env`; tampoco copiar ni publicar contraseñas.
2. Copiar el contenido de esta versión actualizada a tu proyecto, **sin borrar** archivos propios de configuración o datos. Si se utiliza el ZIP completo, extraerlo en una carpeta nueva y copiar el `.env` local de tu instalación anterior a esa carpeta (sin compartirlo).
3. Activar el entorno virtual: `\.venv\Scripts\Activate.ps1` (si creaste uno dentro de la carpeta), e instalar dependencias cuando sea necesario: `pip install -r requirements.txt`.
4. Comprobar la conexión: `python scripts/verificar_conexion.py`.
5. Ver migraciones pendientes: `python scripts/migrar.py`. Debe aparecer `004_captura_horas_diarias.sql` si las anteriores ya estaban aplicadas.
6. Aplicar las migraciones: `python scripts/migrar.py --aplicar`. **Este comando hace un respaldo antes de modificar la estructura** y solo aplica las pendientes. No ejecutes el script SQL base, que es para una instalación nueva.
7. Arrancar SIGSER: `python run.py` y acceder desde `http://127.0.0.1:5000`.
8. Iniciar sesión con una cuenta `estudiante` que tenga asignación activa y una cuenta `empresa` vinculada a la empresa dueña del proyecto. Si la empresa no tiene cuenta vinculada, se debe asignar correctamente antes de probar.

## Prueba manual recomendada

- Estudiante registra 4.5 h de hoy → estado **pendiente**; el total validado **no aumenta**.
- Empresa propietaria del proyecto abre la bitácora del alumno y pulsa **Validar** → estado **validada**; el total aumenta 4.5 h.
- Alumno intenta registrar otras 8 h para hoy → rechazo por exceder 12 h sumadas.
- Empresa registra 2 h para otro día → aparecen inmediatamente **validadas** y atribuibles a esa empresa.
- Empresa diferente no debe ver ni poder modificar la asignación.
- Estudiante no debe ver horas de otro alumno.

## Archivos añadidos o cambiados

Nuevos: `app/datos/horas.py`, `app/rutas/horas.py`, `app/templates/horas_inicio.html`, `app/templates/horas_detalle.html`, `migraciones/004_captura_horas_diarias.sql`.

Modificados: `app/__init__.py`, `app/servicios/menu.py`.

## Estado de validación

Se verificó que los archivos Python compilan correctamente. **No se ejecutaron pruebas integradas con MySQL/Flask en este entorno**, porque no contiene una conexión a tu base real ni las dependencias de la aplicación. Comprueba los flujos anteriores en una base de pruebas o copia respaldada antes de utilizar datos reales.
