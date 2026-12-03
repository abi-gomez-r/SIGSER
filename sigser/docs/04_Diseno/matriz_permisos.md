# Matriz de permisos — módulo 1 (PROVISIONAL)

Decidida con el equipo en el Incremento 1 y **pendiente de ratificación institucional**. La Fase 4 agrupa "administrador / personal administrativo" en un solo perfil; el equipo decidió **separarlos**, de acuerdo con la instrucción de no confundir al administrador técnico con el personal administrativo. Los permisos se verifican en el servidor (`app/servicios/permisos.py`), no solo ocultando botones.

| Operación | Admin. técnico | Personal admin. | Coordinador | Jefe de carrera | Estudiante | Empresa |
|---|---|---|---|---|---|---|
| Crear cuentas de personal (admin., personal, coordinador, jefe, empresa) | Sí | No | No | No | No | No |
| Asignar o cambiar rol | Sí (no el propio) | No | No | No | No | No |
| Activar/desactivar cuentas | Todas (no la propia) | Solo estudiantes | No | No | No | No |
| Restablecer contraseña temporal | Todas (no la propia) | Solo estudiantes | No | No | No | No |
| Registrar y editar datos académicos del estudiante (control, carrera, semestre, créditos, asesores) | **No** | Sí | No | No | No | No |
| Consultar lista y ficha de estudiantes | **No** | Sí | Solo lectura | Solo lectura | Solo la propia | No |
| Actualizar teléfono propio | — | — | — | — | Sí | — |
| Cambiar la propia contraseña | Sí | Sí | Sí | Sí | Sí | Sí |

## Decisiones y supuestos
- **Asesor:** no es un perfil de acceso. La Fase 3 exige aprobación antes de crearlo; por eso los asesores son dos campos de texto de la ficha del estudiante (`asesor_interno`, `asesor_externo`). El rol `asesor` sigue en la tabla `roles` pero no se asigna a cuentas.
- **Créditos y asesores:** los captura el personal administrativo; el estudiante solo los ve.
- **Alcance por carrera:** coordinador y jefe de carrera ven **todas** las carreras porque no hay una regla institucional confirmada. Pendiente de ratificar.
- **Excepción en módulos 2 y 3:** `personal_administrativo` se agregó a la lista de roles de `empresas.py` y `proyectos.py` para que conserve el acceso de gestión. El administrador técnico sigue ahí hasta que el Incremento 2 revise esos permisos.
- **Efecto inmediato:** en cada petición se consulta el estado de la cuenta; desactivar una cuenta o cambiar su rol surte efecto sin esperar a que cierre sesión.
- **Contraseñas temporales:** toda cuenta nueva o restablecida debe cambiar su contraseña en el primer acceso.
- **Intentos de acceso:** 5 intentos fallidos bloquean la cuenta 15 minutos (valores provisionales; variables `LOGIN_MAX_INTENTOS` y `LOGIN_MINUTOS_BLOQUEO`).

---

# Ampliación del Incremento 2 — postulaciones y reportes de avance (PROVISIONAL)

| Operación | Admin. técnico | Personal admin. | Coordinador | Jefe de carrera | Estudiante | Empresa |
|---|---|---|---|---|---|---|
| Ver proyectos abiertos de una modalidad y postularse | No | No | No | No | Sí (solo cuenta con ficha) | No |
| Consultar la lista y el detalle de postulaciones de una modalidad | No | Solo lectura | Sí | Solo lectura | Solo las propias | No |
| Poner en revisión, aprobar o rechazar una postulación | No | No | **Sí** | No | No | No |
| Cancelar una postulación (enviada o en revisión) | No | No | No | No | Solo la propia | No |
| Subir reportes de avance (PDF) | No | No | No | No | Solo con asignación activa en esa modalidad | No |
| Revisar reportes (aceptar o rechazar con observación) | No | **Sí** | **Sí** | No | No | No |
| Descargar un reporte | No | Sí | Sí | No | Solo los propios | No |

## Reglas y supuestos del Incremento 2
- **Dos secciones:** Servicio social (`/servicio-social/`) y Residencias profesionales (`/residencias/`). La modalidad se deriva del tipo del proyecto; no hay cambios de base de datos para eso.
- **Una asignación activa por estudiante** (regla ya existente en la base): aprobar una postulación crea la asignación; si el estudiante ya tiene una activa, no se aprueba otra, sea de la misma modalidad o de la otra. Pendiente confirmar con la institución si debe permitirse una de cada modalidad.
- **Postulaciones simultáneas:** un estudiante puede tener varias pendientes; solo una puede aprobarse mientras la asignación esté activa. No hay un límite definido.
- **Cupo:** se descuentan las asignaciones activas y concluidas; no se aprueba si el proyecto está lleno.
- **Rechazar exige motivo** (mínimo 5 caracteres), tanto en postulaciones como en reportes.
- **Estados finales:** aprobada, rechazada y cancelada no se vuelven a modificar.
- **Jefe de carrera y reportes:** quedó **sin acceso** a los reportes de avance porque la decisión solo nombró a coordinador y personal administrativo. Cambiarlo es una línea (`REVISAN` en `app/rutas/reportes.py` y `CON_REPORTES` en `app/servicios/menu.py`).
- **Reportes:** solo PDF, hasta 5 MB (`REPORTE_MAX_MB`), sin contraseña; se revisa el contenido del archivo, no solo la extensión. Se guardan con un nombre aleatorio en `almacenamiento/` (fuera de `static` y de Git) y se entregan únicamente por una ruta con permisos. No hay análisis antivirus.
- **Sin límite de reportes** por estudiante ni periodicidad definida.
