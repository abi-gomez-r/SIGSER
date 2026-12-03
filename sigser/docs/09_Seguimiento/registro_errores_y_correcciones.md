# Registro de errores y correcciones

"Corregido" = resuelto y con prueba o verificación indicada. "Abierto" = pendiente. Cuando existan, cada hallazgo debe ligarse a una incidencia real de Jira.

| ID | Hallazgo | Estado | Incremento | Evidencia |
|---|---|---|---|---|
| H-01 | `debug=True` fijo en `app.py` | Corregido | 0 | `Config.DEBUG` por `FLASK_DEBUG`; `test_config_seguridad_por_defecto` |
| H-02 | El módulo 2 importaba `auth.py` y `config.py` que no venían en su ZIP | Corregido | 0 | La app arranca y la suite de pruebas pasa |
| H-03 | `SESSION_COOKIE_SECURE` comentada | Parcial | 0 / despliegue | Se controla con `SESSION_COOKIE_SECURE`; falta activarla con HTTPS |
| H-04 | Hash de contraseña repetido en varios archivos | Corregido | 1 | Todo pasa por `app/servicios/seguridad.py` (incluido `crear_usuario.py`) |
| H-05 | Login solo por correo (RF-02) | Corregido | 1 | `test_login_con_numero_de_control_usuario_y_correo` |
| H-06 | Faltaban créditos y asesores del estudiante (RF-01) | Corregido | 1 | `test_personal_registra_estudiante_con_creditos_y_asesores` |
| H-07 | `/admin/usuarios` solo listaba; no había alta de otros roles | Corregido | 1 | `test_administrador_crea_cuentas_de_personal_con_contrasena_temporal` |
| H-08 | `administrador` hacía todo y la Fase 4 lo une con personal administrativo | Corregido (decisión del equipo, por ratificar) | 1 | `docs/04_Diseno/matriz_permisos.md`; `test_rutas_denegadas_por_rol_sin_consultar_la_base` |
| H-09 | Permisos solo por rol, sin control por registro propio | Parcial | 1 a 4 | Módulo 1 verificado (`test_estudiante_solo_puede_ver_su_propia_ficha`); faltan módulos 2 a 6 |
| H-10 | Sin límite de intentos de login | Corregido | 1 | `test_bloqueo_tras_intentos_fallidos_y_acceso_al_vencer` |
| H-11 | Excepciones de MySQL se descartaban sin registrarlas | Parcial | 1 | Registradas en estudiantes y usuarios (`logs/sigser.log`); siguen sin registrarse en empresas y proyectos (Incremento 2) |
| H-12 | Sin cambio de contraseña (contraseña temporal) | Corregido | 1 | `test_cuenta_con_contrasena_temporal_debe_cambiarla_antes_de_continuar` |
| H-13 | El estudiante no puede consultar el catálogo de empresas (RF-05) | Parcial: ve la empresa de cada proyecto; sigue sin catálogo | 2 | `test_cada_modalidad_muestra_solo_sus_proyectos` |
| H-14 | Sin propuestas de estudiantes ni autor en proyectos (RF-08) | Abierto | 2 | — |
| H-15 | La empresa ve todos los proyectos abiertos | Abierto | 2 | — |
| H-16 | 480 horas por defecto en `proyectos.py` | Abierto, decisión pendiente | 2 / 4 | — |
| H-17 | Bootstrap cargado desde CDN | Corregido | 0 | CSS local; `test_bootstrap_se_sirve_localmente_y_las_paginas_no_usan_cdn` |
| H-18 | Coordinador y jefe de carrera ven todas las carreras | Abierto, decisión institucional pendiente | 1 a 3 | `docs/04_Diseno/matriz_permisos.md` |
| H-19 | Un intento fallido al cambiar la contraseña desde una sesión abierta no suma al límite de intentos | Abierto (menor) | 6 | — |
| H-20 | Las cuentas con rol `empresa` creadas por el administrador no quedan ligadas a una empresa | Abierto | 2 | — |
| H-21 | Los datos de empresas y proyectos no pasan por la capa `app/datos` (SQL dentro de las rutas) | Abierto (deuda técnica) | 2 a 3 | `docs/05_Construccion/arquitectura.md` |
| H-22 | Error 500 al registrar en la bitácora la decisión de una postulación (parámetro `accion` duplicado), después de guardarla | Corregido | 2 | `test_la_decision_registra_en_bitacora_sin_errores_del_servidor` (falla con el código anterior) y vigilancia de errores 500 en la suite |
| H-23 | El logo oficial del ITSJR no está incluido en el proyecto | Abierto: falta el archivo | 2 | Colocar `app/static/img/logo_itsjr.png` (ver `LEEME.txt`) |
| H-24 | El diseño visual no se ha verificado en un navegador real ni en dispositivos móviles | Abierto | 2 | `docs/06_Pruebas/resultados_incremento2.md` |
| H-25 | El jefe de carrera no tiene acceso a los reportes de avance | Abierto, decisión pendiente | 2 | `docs/04_Diseno/matriz_permisos.md` |
| H-26 | Los PDF no pasan por antivirus; sin límite ni periodicidad de reportes | Abierto (menor) | 6 | — |
| H-27 | Postulaciones simultáneas sin límite; una sola asignación activa entre ambas modalidades | Abierto, decisión institucional pendiente | 2 | `docs/04_Diseno/matriz_permisos.md` |
| H-28 | Propuestas de estudiantes (RF-08 a RF-11), horas (RF-20 a RF-23) y formatos (RF-17 a RF-19) siguen sin implementar por el recorte de alcance | Abierto | 3 en adelante | `docs/09_Seguimiento/solicitudes_de_cambio.md` (SC-01) |
