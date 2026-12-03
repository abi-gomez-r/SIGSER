# Organización del repositorio SIGSER

## Datos del documento

| Campo | Valor |
|---|---|
| Proyecto | Sistema Integral de Gestión de Servicio Social y Residencias Profesionales (SIGSER) |
| Fase | 2. Planeación |
| Versión | 1.0 |
| Fecha | 03/12/2026 |
| Fuente utilizada | `SIGSER_estable_control_horas.zip` |
| Repositorio | `SIGSER` |
| Responsable | Equipo SIGSER |

## Historial de cambios

| Versión | Fecha | Autor | Descripción |
|---|---|---|---|
| 1.0 | 03/12/2026 | Equipo SIGSER | Organización inicial del código, documentación y ramas. |

## 1. Objetivo

Organizar el proyecto conforme al checklist de Gestión de Proyectos de
Software, separando el código fuente, la documentación por fase y las copias
de respaldo. También se estableció una estructura GitFlow para trabajar con
integración, funcionalidades, correcciones y entregas.

## 2. Versión seleccionada

Se tomó como versión principal `SIGSER_estable_control_horas`, por ser la
versión más reciente indicada por el equipo. Se integraron sus archivos en la
carpeta `sigser/`, incluyendo:

- Aplicación Flask y sus módulos de rutas, servicios y datos.
- Migraciones de base de datos `000` a `004`.
- Funcionalidad de captura y consulta de horas.
- Pruebas automatizadas de los incrementos disponibles.
- Manual de instalación, README y CHANGELOG.

## 3. Organización de carpetas

La documentación quedó dentro de `sigser/docs/` y se dividió conforme a las
nueve fases del checklist:

| Carpeta | Fase | Contenido principal |
|---|---|---|
| `01_Inicio/` | Inicio | Documento de inicio del proyecto. |
| `02_Planeacion/` | Planeación | Estrategia de ramas y este documento. |
| `03_Analisis/` | Análisis | Documento y evidencias de análisis. |
| `04_Diseno/` | Diseño | Matrices de requisitos, permisos y trazabilidad. |
| `05_Construccion/` | Construcción | Arquitectura y código fuente. |
| `06_Pruebas/` | Pruebas | Resultados de pruebas por incremento. |
| `07_Implementacion/` | Implementación | Espacio reservado para manuales y despliegue. |
| `08_Cierre/` | Cierre | Espacio reservado para acta e informe final. |
| `09_Seguimiento/` | Seguimiento | Cambios, errores y correcciones. |

Las carpetas que todavía no tienen documentos conservan un archivo
`.gitkeep`, para que la estructura solicitada sea visible desde Git.

## 4. Estrategia de ramas

Se crearon las siguientes ramas locales:

| Rama | Propósito |
|---|---|
| `main` | Versión estable y entregable. |
| `develop` | Integración del trabajo del equipo. |
| `feature/SIGSER-fase-01-inicio` | Trabajo de la fase de Inicio. |
| `feature/SIGSER-fase-02-planeacion` | Trabajo de la fase de Planeación. |
| `feature/SIGSER-fase-03-analisis` | Trabajo de la fase de Análisis. |
| `feature/SIGSER-fase-04-diseno` | Trabajo de la fase de Diseño. |
| `feature/SIGSER-fase-05-construccion` | Trabajo de la fase de Construcción. |
| `feature/SIGSER-fase-06-pruebas` | Trabajo de la fase de Pruebas. |
| `feature/SIGSER-fase-07-implementacion` | Trabajo de la fase de Implementación. |
| `feature/SIGSER-fase-08-cierre` | Trabajo de la fase de Cierre. |
| `feature/SIGSER-fase-09-seguimiento` | Trabajo de la fase de Seguimiento. |
| `hotfix/SIGSER-correcciones` | Correcciones urgentes sobre la versión estable. |
| `release/v1.0.0` | Preparación de la primera entrega etiquetada. |

Las ramas de funcionalidad deben incluir posteriormente el número real de la
incidencia de Jira, por ejemplo `feature/SIGSER-23-control-horas`. No se
inventaron números de incidencias porque la URL proporcionada identifica el
proyecto, pero no muestra una clave de ticket específica.

## 5. Commit y versión

La organización se registró en el commit:

```text
a7667d3 docs(SIGSER): organiza entregables y version estable
```

También se creó la etiqueta semántica local:

```text
v1.0.0
```

## 6. Archivos excluidos

Se actualizaron las reglas de `.gitignore` para no incorporar al repositorio:

- Archivos `.env` y credenciales.
- Entornos virtuales y cachés de Python.
- Logs y respaldos de base de datos.
- Archivos ZIP y copias de trabajo locales.
- Documentos privados almacenados durante la ejecución.

Las copias originales no se eliminaron; únicamente se dejaron fuera del
entregable versionado para evitar duplicados y archivos sensibles.

## 7. Validación realizada

- Se verificó que la sintaxis de los archivos Python sea válida mediante
  `compileall`.
- Se verificó que el commit no incluya `.env`, respaldos, logs ni entornos
  virtuales.
- La suite de `pytest` no se ejecutó porque el intérprete configurado no tenía
  instalado el paquete `pytest`. Debe ejecutarse después de instalar las
  dependencias de desarrollo:

```powershell
cd sigser
pip install -r requirements-dev.txt
python -m pytest
```

## 8. Pendientes para la entrega

1. Instalar `pytest` y adjuntar el resultado de la suite en `06_Pruebas/`.
2. Completar los documentos de Implementación y Cierre.
3. Registrar los números reales de Jira en las ramas y commits nuevos.
4. Crear Pull Requests con revisión de otra integrante.
5. Publicar las ramas en GitHub y solicitar a la docente acceso al repositorio.
