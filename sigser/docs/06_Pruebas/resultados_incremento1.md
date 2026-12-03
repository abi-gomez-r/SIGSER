# Resultados de pruebas — Incremento 1

**Entorno de ejecución:** entorno de pruebas del asistente (Linux), Python 3.12.3, MySQL 8.0.46, base `sigser_test` con las migraciones 000 y 001 aplicadas.
**Comando:** `SIGSER_PRUEBAS_BD=1 DB_NAME=sigser_test python -m pytest -v`
**Resultado:** 53 pruebas aprobadas, 0 fallidas, 0 omitidas (67 subcasos).

> Estas son pruebas automáticas ejecutadas por el equipo de desarrollo. **No sustituyen** la validación con usuarios (UAT) ni la repetición en el equipo de ustedes: antes de entregar, vuelvan a ejecutarlas y anexen su propia evidencia.

## Pruebas del Incremento 1

| Prueba | Requisito | Tipo | Resultado |
|---|---|---|---|
| `test_login_pide_un_identificador_flexible` | RF-02 | sin BD | Aprobada |
| `test_nombre_de_usuario_valido_e_invalido` | RF-02 | sin BD | Aprobada |
| `test_posts_de_cuenta_sin_token_csrf_son_rechazados` | RNF-02 (CSRF) | sin BD | Aprobada |
| `test_quien_puede_gestionar_que_cuentas` | RF-03 | sin BD | Aprobada |
| `test_reglas_de_contrasena` | RNF-03 | sin BD | Aprobada |
| `test_roles_asignables_no_incluyen_estudiante_ni_asesor` | RF-03 | sin BD | Aprobada |
| `test_rutas_denegadas_por_rol_sin_consultar_la_base` | RNF-02 | sin BD | Aprobada |
| `test_administrador_crea_cuentas_de_personal_con_contrasena_temporal` | RF-03 | con MySQL | Aprobada |
| `test_administrador_desactiva_y_restablece_contrasena_de_otra_cuenta` | RF-03 | con MySQL | Aprobada |
| `test_administrador_no_puede_crear_estudiantes_ni_asesores_por_este_medio` | RF-03 | con MySQL | Aprobada |
| `test_administrador_no_puede_desactivarse_ni_cambiarse_el_rol` | RF-03 | con MySQL | Aprobada |
| `test_administrador_no_ve_ni_edita_datos_academicos_de_estudiantes` | RF-04, RNF-04 | con MySQL | Aprobada |
| `test_bloqueo_tras_intentos_fallidos_y_acceso_al_vencer` | RNF-01 | con MySQL | Aprobada |
| `test_cambio_de_contrasena_rechaza_datos_invalidos` | RNF-03 | con MySQL | Aprobada |
| `test_cambio_de_rol_surte_efecto_en_la_sesion_abierta` | RNF-02 | con MySQL | Aprobada |
| `test_coordinador_y_jefe_de_carrera_consultan_solo_en_lectura` | RF-04 | con MySQL | Aprobada |
| `test_credenciales_invalidas_dan_el_mismo_mensaje_generico` | RF-02, RNF-01 | con MySQL | Aprobada |
| `test_creditos_y_asesores_son_opcionales_pero_validados` | RF-01 | con MySQL | Aprobada |
| `test_cuenta_con_contrasena_temporal_debe_cambiarla_antes_de_continuar` | RF-03, RNF-03 | con MySQL | Aprobada |
| `test_cuenta_desactivada_pierde_la_sesion_abierta` | RF-03, RNF-02 | con MySQL | Aprobada |
| `test_estudiante_nuevo_entra_con_su_numero_de_control_y_cambia_la_contrasena_temporal` | RF-02, RF-03 | con MySQL | Aprobada |
| `test_estudiante_solo_modifica_su_telefono` | RF-04 | con MySQL | Aprobada |
| `test_estudiante_solo_puede_ver_su_propia_ficha` | RF-04, RNF-04 | con MySQL | Aprobada |
| `test_la_bitacora_registra_eventos_sin_contrasenas_ni_identificadores_escritos` | Registro de operaciones (§9) | con MySQL | Aprobada |
| `test_login_con_numero_de_control_usuario_y_correo` | RF-02 | con MySQL | Aprobada |
| `test_migracion_agrega_roles_nuevos_y_conserva_asesor` | Migración 001 | con MySQL | Aprobada |
| `test_nombre_de_usuario_duplicado_o_con_formato_invalido_se_rechaza` | RF-02, RF-03 | con MySQL | Aprobada |
| `test_personal_administrativo_conserva_acceso_a_empresas_y_proyectos` | Excepción autorizada (Inc. 1) | con MySQL | Aprobada |
| `test_personal_edita_creditos_y_asesores` | RF-01 | con MySQL | Aprobada |
| `test_personal_registra_estudiante_con_creditos_y_asesores` | RF-01 | con MySQL | Aprobada |
| `test_personal_restablece_la_contrasena_de_un_estudiante_y_levanta_el_bloqueo` | RF-03, RNF-01 | con MySQL | Aprobada |

## Pruebas de línea base (Incremento 0, ajustadas al Incremento 1)

| Prueba | Tipo | Resultado |
|---|---|---|
| `test_app_registra_todas_las_rutas_de_los_modulos_1_y_2` | sin BD | Aprobada |
| `test_bootstrap_se_sirve_localmente_y_las_paginas_no_usan_cdn` | sin BD | Aprobada |
| `test_config_seguridad_por_defecto` | sin BD | Aprobada |
| `test_coordinador_no_entra_a_gestion_de_usuarios` | sin BD | Aprobada |
| `test_dividir_sentencias_con_separador_conserva_cuerpo_de_trigger` | sin BD | Aprobada |
| `test_dividir_sentencias_modo_simple_ignora_comentarios` | sin BD | Aprobada |
| `test_estudiante_recibe_403_en_rutas_de_gestion` | sin BD | Aprobada |
| `test_hash_de_contrasena_es_bcrypt_y_no_texto_plano` | sin BD | Aprobada |
| `test_listar_archivos_ordena_e_ignora_nombres_invalidos` | sin BD | Aprobada |
| `test_login_muestra_formulario` | sin BD | Aprobada |
| `test_migracion_linea_base_existe_y_es_valida` | sin BD | Aprobada |
| `test_post_sin_token_csrf_es_rechazado` | sin BD | Aprobada |
| `test_reportlab_genera_pdf_y_pypdf_lo_lee` | sin BD | Aprobada |
| `test_rutas_protegidas_redirigen_a_login_sin_sesion` | sin BD | Aprobada |
| `test_cuenta_desactivada_no_puede_entrar` | con MySQL | Aprobada |
| `test_estudiante_autenticado_recibe_403_en_gestion` | con MySQL | Aprobada |
| `test_estudiante_duplicado_por_numero_de_control_es_rechazado` | con MySQL | Aprobada |
| `test_login_con_contrasena_incorrecta_da_401` | con MySQL | Aprobada |
| `test_login_correcto_redirige_al_panel_y_guarda_rol` | con MySQL | Aprobada |
| `test_migraciones_pendientes_aplicar_y_no_repetir` | con MySQL | Aprobada |
| `test_personal_registra_estudiante_y_lo_desactiva` | con MySQL | Aprobada |
| `test_respaldo_genera_archivo_con_el_esquema` | con MySQL | Aprobada |

## Verificación manual adicional (migración con datos previos)
Se creó un administrador y un estudiante con el esquema del Incremento 0, se aplicó `scripts/migrar.py --aplicar` (con respaldo previo) y se comprobó:
- Las cuentas previas quedaron intactas y sin contraseña temporal forzada.
- El administrador entra por correo y recibe 403 en `/estudiantes/`.
- El estudiante entra por número de control y por correo.

## Pendiente de probar
- Ejecución en Windows con la base real del equipo.
- Pruebas de interfaz en navegador y de adaptación a pantallas (RNF-18, RNF-19).
- Validación con usuarios (UAT) de los permisos provisionales de `docs/04_Diseno/matriz_permisos.md`.
