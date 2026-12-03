# Resultados de pruebas — Incremento 2

**Entorno de ejecución:** entorno de pruebas del asistente (Linux), Python 3.12.3, MySQL 8.0.46, base `sigser_test` con las migraciones 000, 001 y 002 aplicadas.
**Comando:** `SIGSER_PRUEBAS_BD=1 DB_NAME=sigser_test python -m pytest -v`
**Resultado:** 85 pruebas aprobadas, 0 fallidas, 0 omitidas (111 subcasos): 32 nuevas de este incremento y 53 de los incrementos 0 y 1, que siguen pasando.

> Son pruebas automáticas del equipo de desarrollo. **No sustituyen** la validación con usuarios (UAT) ni la ejecución en el equipo de ustedes. **No verifican la apariencia visual**: el diseño no se ha visto en un navegador real ni en dispositivos móviles.

## Pruebas nuevas del Incremento 2

| Prueba | Requisito o tema | Tipo | Resultado |
|---|---|---|---|
| `test_cabeceras_de_seguridad_y_pagina_de_error` | Seguridad (§9) | sin BD | Aprobada |
| `test_logo_en_la_esquina_superior_izquierda_o_marcador_si_falta` | Logo institucional | sin BD | Aprobada |
| `test_menu_por_rol` | Interfaz por rol | sin BD | Aprobada |
| `test_modalidad_desconocida_da_404_y_las_dos_existen` | Separación por modalidad | sin BD | Aprobada |
| `test_posts_de_postulaciones_y_reportes_sin_token_csrf_son_rechazados` | RNF-02 (CSRF) | sin BD | Aprobada |
| `test_rutas_de_modalidad_denegadas_por_rol_sin_consultar_la_base` | RNF-02 | sin BD | Aprobada |
| `test_transiciones_de_estado_de_una_postulacion` | RF-14 | sin BD | Aprobada |
| `test_validacion_de_reportes_pdf` | Validación de PDF (§9) | sin BD | Aprobada |
| `test_aprobar_respeta_el_cupo_del_proyecto` | RF-13 (cupo) | con MySQL | Aprobada |
| `test_cada_modalidad_muestra_solo_sus_proyectos` | Separación por modalidad | con MySQL | Aprobada |
| `test_coordinador_revisa_aprueba_y_se_crea_la_asignacion` | RF-15, RF-16 | con MySQL | Aprobada |
| `test_coordinador_y_personal_revisan_reportes` | Reportes de avance (revisión) | con MySQL | Aprobada |
| `test_el_menu_de_cada_rol_solo_enlaza_paginas_permitidas` | Interfaz por rol | con MySQL | Aprobada |
| `test_el_panel_muestra_las_tarjetas_de_cada_rol` | Interfaz por rol | con MySQL | Aprobada |
| `test_estudiante_cancela_su_postulacion_una_sola_vez` | RF-14 | con MySQL | Aprobada |
| `test_estudiante_no_ve_ni_cancela_postulaciones_ajenas` | RF-04, RNF-04 | con MySQL | Aprobada |
| `test_estudiante_se_postula_y_queda_enviada_con_historial` | RF-12, RF-13, RF-14 | con MySQL | Aprobada |
| `test_estudiante_sube_un_pdf_valido_que_queda_pendiente_y_privado` | Reportes de avance, almacenamiento privado | con MySQL | Aprobada |
| `test_jefe_y_personal_consultan_pero_no_deciden` | RF-15, RNF-02 | con MySQL | Aprobada |
| `test_la_bitacora_registra_postulaciones_decisiones_y_reportes` | Registro de operaciones (§9) | con MySQL | Aprobada |
| `test_la_decision_registra_en_bitacora_sin_errores_del_servidor` | Regresión (error 500 corregido) | con MySQL | Aprobada |
| `test_la_subida_rechaza_archivos_invalidos_y_no_guarda_nada` | Validación de PDF (§9) | con MySQL | Aprobada |
| `test_las_paginas_usan_recursos_locales_y_el_logo_o_su_marcador` | Interfaz, logo | con MySQL | Aprobada |
| `test_los_estados_finales_no_se_vuelven_a_decidir` | RF-14 (transiciones) | con MySQL | Aprobada |
| `test_los_reportes_se_listan_por_modalidad` | Separación por modalidad | con MySQL | Aprobada |
| `test_no_se_postula_a_proyectos_cerrados_ni_sin_lugares` | RF-12 | con MySQL | Aprobada |
| `test_postulacion_duplicada_o_a_proyecto_de_otra_modalidad_se_rechaza` | RF-12 | con MySQL | Aprobada |
| `test_quien_puede_descargar_un_reporte` | RNF-02, RNF-04 | con MySQL | Aprobada |
| `test_rechazar_exige_motivo_y_el_estudiante_lo_ve` | RF-16 | con MySQL | Aprobada |
| `test_sin_asignacion_activa_no_se_pueden_subir_reportes` | Reportes de avance | con MySQL | Aprobada |
| `test_solo_los_estudiantes_pueden_postular` | RNF-02 | con MySQL | Aprobada |
| `test_un_estudiante_no_puede_tener_dos_asignaciones_activas` | Regla de asignación única | con MySQL | Aprobada |

## Defecto encontrado y corregido durante el incremento
Al registrar en la bitácora la decisión de un coordinador, la ruta devolvía error 500 (`TypeError: registrar_evento() got multiple values for argument 'accion'`) **después** de guardar la decisión. Las primeras pruebas solo revisaban la base de datos y no lo detectaron; lo reveló el registro de una prueba fallida por otra causa.
- Corrección: `registrar_evento(evento, /, **detalle)` ya no choca con ningún nombre de dato.
- Prueba de regresión: `test_la_decision_registra_en_bitacora_sin_errores_del_servidor` (se comprobó que falla con el código anterior: `500 != 302`).
- Vigilancia permanente: al terminar cada grupo de pruebas con MySQL se revisa la bitácora y, si hay una excepción no controlada, la suite falla.

## Pendiente de probar
- Apariencia y adaptación a pantallas (navegador de escritorio, tableta y teléfono).
- Colocación y visualización del logo oficial (`app/static/img/logo_itsjr.png`).
- Ejecución en Windows con la base real del equipo.
- Validación con usuarios (UAT) de los permisos y reglas provisionales.
