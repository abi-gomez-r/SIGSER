# Registro de errores y correcciones

Hallazgos del análisis y del Incremento 0. "Abierto" = pendiente; "Corregido" = con prueba o verificación indicada. Cuando existan, cada hallazgo debe ligarse a una incidencia real de Jira.

| ID | Hallazgo | Estado | Incremento | Evidencia |
|---|---|---|---|---|
| H-01 | `debug=True` fijo en `app.py` | Corregido | 0 | `Config.DEBUG` por `FLASK_DEBUG`; `test_config_seguridad_por_defecto` |
| H-02 | El módulo 2 importaba `auth.py` y `config.py` que no venían en su ZIP | Corregido | 0 | La app arranca y la suite de pruebas pasa |
| H-03 | `SESSION_COOKIE_SECURE` comentada | Parcial | 0 / despliegue | Ahora se controla con `SESSION_COOKIE_SECURE`; falta activarla con HTTPS |
| H-04 | Hash de contraseña repetido en varios archivos | Abierto (menor) | 1 | `seguridad.py` existe; `auth.py` y `crear_usuario.py` usan bcrypt directo |
| H-05 | Login solo por correo (RF-02) | Abierto | 1 | — |
| H-06 | Faltan créditos y asesores del estudiante (RF-01) | Abierto | 1 | — |
| H-07 | `/admin/usuarios` solo lista; no hay alta de otros roles | Abierto | 1 | — |
| H-08 | `administrador` hace todo; la Fase 4 lo une con personal administrativo | Abierto, decisión pendiente | 1 | — |
| H-09 | Permisos solo por rol, sin control por registro propio | Abierto | 1 a 4 | — |
| H-10 | Sin límite de intentos de login | Abierto | 1 | — |
| H-11 | Excepciones de MySQL se descartan sin registrarlas | Abierto | 1 | — |
| H-12 | Sin flujo de cambio de contraseña (contraseña temporal) | Abierto | 1 | — |
| H-13 | El estudiante no puede consultar empresas (RF-05) | Abierto | 2 | — |
| H-14 | Sin propuestas de estudiantes ni autor en proyectos (RF-08) | Abierto | 2 | — |
| H-15 | La empresa ve todos los proyectos abiertos | Abierto | 2 | — |
| H-16 | 480 horas por defecto en `proyectos.py` | Abierto, decisión pendiente | 2 / 4 | — |
| H-17 | Bootstrap cargado desde CDN | Corregido | 0 | CSS local en `app/static/vendor/bootstrap`; `test_bootstrap_se_sirve_localmente_y_las_paginas_no_usan_cdn` |
