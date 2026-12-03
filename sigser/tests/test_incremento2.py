"""Pruebas del Incremento 2: postulaciones, separación por modalidad, reportes de avance en PDF,
interfaz por rol y logo (RF-12 a RF-16 y documentos PDF).

Sin base de datos:   python -m pytest
Con MySQL (_test):   SIGSER_PRUEBAS_BD=1 DB_NAME=sigser_test python -m pytest
La base de pruebas debe tener aplicadas las migraciones 001 y 002.
"""
import io
import re
import unittest
from pathlib import Path

from werkzeug.datastructures import FileStorage

from ayudas import CLAVE, CON_BD, MOTIVO_SIN_BD, BaseConBD, pdf_bytes, pdf_cifrado
from app import create_app
from app.config import Config
from app.servicios.menu import construir_menu
from app.servicios.reportes import ruta_segura, validar_reporte
from app.servicios.solicitudes import puede_transicionar

SS, RES = "servicio-social", "residencias"


def _archivo(contenido, nombre="reporte.pdf"):
    return FileStorage(stream=io.BytesIO(contenido), filename=nombre)


class PruebasSinBD(unittest.TestCase):
    """No usan MySQL."""

    def setUp(self):
        self.app = create_app()
        self.cliente = self.app.test_client()

    def _como(self, rol):
        with self.cliente.session_transaction() as s:
            s.update(id_usuario=1, nombre="Prueba", rol=rol)

    def test_transiciones_de_estado_de_una_postulacion(self):
        self.assertTrue(puede_transicionar("enviada", "en_revision"))
        self.assertTrue(puede_transicionar("en_revision", "aprobada"))
        self.assertTrue(puede_transicionar("enviada", "cancelada"))
        for final in ("aprobada", "rechazada", "cancelada"):
            for destino in ("enviada", "en_revision", "aprobada", "rechazada", "cancelada"):
                self.assertFalse(puede_transicionar(final, destino), (final, destino))
        self.assertFalse(puede_transicionar("en_revision", "enviada"))

    def test_modalidad_desconocida_da_404_y_las_dos_existen(self):
        self.assertEqual(self.cliente.get("/otra-modalidad/").status_code, 404)
        for ruta in (f"/{SS}/", f"/{RES}/", f"/{SS}/reportes", f"/{RES}/reportes"):
            self.assertEqual(self.cliente.get(ruta).status_code, 302, ruta)  # piden iniciar sesión

    def test_rutas_de_modalidad_denegadas_por_rol_sin_consultar_la_base(self):
        denegadas = {
            "administrador": [f"/{SS}/", f"/{RES}/", f"/{SS}/reportes", f"/{SS}/postulaciones/1"],
            "empresa": [f"/{SS}/", f"/{RES}/reportes"],
            "jefe_carrera": [f"/{SS}/reportes", f"/{RES}/reportes", f"/{SS}/reportes/1/descargar"],
            "coordinador": [],
            "estudiante": [],
        }
        for rol, rutas in denegadas.items():
            for ruta in rutas:
                with self.subTest(rol=rol, ruta=ruta):
                    self._como(rol)
                    self.assertEqual(self.cliente.get(ruta).status_code, 403)

    def test_posts_de_postulaciones_y_reportes_sin_token_csrf_son_rechazados(self):
        for ruta in (f"/{SS}/proyectos/1/postular", f"/{SS}/postulaciones/1/decision",
                     f"/{SS}/postulaciones/1/cancelar", f"/{SS}/reportes/subir",
                     f"/{SS}/reportes/1/revision"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.post(ruta, data={}).status_code, 400)

    def test_menu_por_rol(self):
        def etiquetas(rol):
            with self.app.test_request_context("/"):
                return [i["etiqueta"] for sec in construir_menu(rol, "/") for i in sec["items"]]
        est = etiquetas("estudiante")
        self.assertEqual(est.count("Reportes de avance"), 2)   # una por modalidad
        self.assertIn("Mi perfil", est)
        self.assertNotIn("Estudiantes", est)
        self.assertNotIn("Reportes de avance", etiquetas("jefe_carrera"))
        self.assertIn("Estudiantes", etiquetas("jefe_carrera"))
        adm = etiquetas("administrador")
        self.assertIn("Cuentas de usuario", adm)
        self.assertNotIn("Postulaciones", adm)
        self.assertEqual(etiquetas("empresa"), ["Inicio", "Cambiar contraseña"])
        with self.app.test_request_context("/"):
            titulos = [s["titulo"] for s in construir_menu("coordinador", "/")]
        self.assertIn("Servicio social", titulos)
        self.assertIn("Residencias profesionales", titulos)

    def test_cabeceras_de_seguridad_y_pagina_de_error(self):
        r = self.cliente.get("/login")
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(r.headers["X-Frame-Options"], "DENY")
        pagina = self.cliente.get("/no-existe-xyz").get_data(as_text=True)
        self.assertIn("Página no encontrada", pagina)

    def test_logo_en_la_esquina_superior_izquierda_o_marcador_si_falta(self):
        carpeta = Path(self.app.static_folder) / "img"
        existente = [p for p in carpeta.glob("logo_itsjr.*")]
        if existente:                       # ya colocaron el logo oficial
            html = self.cliente.get("/login").get_data(as_text=True)
            self.assertIn('class="marca-logo"', html)
            self.assertIn("Instituto Tecnológico de San Juan del Río", html)
            return
        html = self.cliente.get("/login").get_data(as_text=True)
        self.assertNotIn('class="marca-logo"', html)       # sin archivo: marcador de texto, no un logo inventado
        self.assertIn("ITSJR", html)
        provisional = carpeta / "logo_itsjr.png"
        carpeta.mkdir(parents=True, exist_ok=True)
        provisional.write_bytes(b"\x89PNG\r\n\x1a\n")
        try:
            html = self.app.test_client().get("/login").get_data(as_text=True)
            self.assertIn('class="marca-logo"', html)
            self.assertIn("img/logo_itsjr.png", html)
        finally:
            provisional.unlink()

    def test_validacion_de_reportes_pdf(self):
        with self.app.test_request_context("/"):
            errores, contenido = validar_reporte(_archivo(pdf_bytes()), "Reporte 1")
            self.assertEqual(errores, [])
            self.assertTrue(contenido.startswith(b"%PDF-"))
            maximo = Config.REPORTE_MAX_MB * 1024 * 1024
            malos = {
                "no es .pdf": (_archivo(pdf_bytes(), "reporte.txt"), "Reporte 1"),
                "sin archivo": (None, "Reporte 1"),
                "vacío": (_archivo(b""), "Reporte 1"),
                "falso con extensión .pdf": (_archivo(b"MZ no soy un pdf"), "Reporte 1"),
                "cabecera falsa": (_archivo(b"%PDF-1.4 basura sin estructura"), "Reporte 1"),
                "demasiado grande": (_archivo(b"%PDF-" + b"0" * maximo), "Reporte 1"),
                "con contraseña": (_archivo(pdf_cifrado()), "Reporte 1"),
                "título corto": (_archivo(pdf_bytes()), "ab"),
                "título vacío": (_archivo(pdf_bytes()), "  "),
            }
            for nombre, (archivo, titulo) in malos.items():
                with self.subTest(caso=nombre):
                    errores, contenido = validar_reporte(archivo, titulo)
                    self.assertTrue(errores)
                    self.assertIsNone(contenido)

    def test_ruta_segura_normaliza_separadores_de_windows(self):
        carpeta = Path(Config.ALMACENAMIENTO_DIR) / "reportes" / "7"
        carpeta.mkdir(parents=True, exist_ok=True)
        archivo = carpeta / "reporte.pdf"
        archivo.write_bytes(b"%PDF-prueba")
        try:
            with self.app.app_context():
                encontrada = ruta_segura("reportes\\7\\reporte.pdf")
                fuera = ruta_segura("../reportes/7/reporte.pdf")
            self.assertEqual(encontrada, archivo.resolve())
            self.assertIsNone(fuera)
        finally:
            archivo.unlink()


@unittest.skipUnless(CON_BD, MOTIVO_SIN_BD)
class PruebasConBD(BaseConBD):
    """Usan MySQL real (base *_test con migraciones 001 y 002)."""

    PREFIJO = "prueba_inc2_"

    # ---------- apoyo ----------
    def estudiante(self, sufijo):
        correo, id_est = self.crear_estudiante(sufijo, self.nuevo_control())
        return self.entrar(correo), correo, id_est

    def personal(self, sufijo, rol):
        return self.entrar(self.crear_usuario(sufijo, rol))

    def proyecto(self, sufijo, tipo="servicio_social", cupo=1, estado="abierto"):
        return self.crear_proyecto(self.crear_empresa(sufijo), tipo, sufijo, cupo, estado)

    def postular(self, cliente, modalidad, id_proyecto):
        return cliente.post(f"/{modalidad}/proyectos/{id_proyecto}/postular",
                            data={"csrf_token": self.token(cliente, f"/{modalidad}/")})

    def solicitud(self, id_est, id_proyecto):
        return self.consulta("SELECT * FROM solicitudes WHERE id_estudiante=%s AND id_proyecto=%s",
                             (id_est, id_proyecto))

    def decidir(self, coord, modalidad, id_sol, accion, observacion=""):
        ruta = f"/{modalidad}/postulaciones/{id_sol}"
        r = coord.post(ruta + "/decision", data={"accion": accion, "observacion": observacion,
                                                 "csrf_token": self.token(coord, ruta)})
        self.assertEqual(r.status_code, 302, "la decisión debe responder con redirección, no con error")
        return r

    def aprobada(self, sufijo, modalidad=SS, tipo="servicio_social", cupo=1):
        """Estudiante con una postulación aprobada. Devuelve (cliente, id_est, id_proyecto, id_sol)."""
        cliente, _, id_est = self.estudiante(f"{sufijo}_est")
        id_proy = self.proyecto(sufijo, tipo, cupo)
        self.assertEqual(self.postular(cliente, modalidad, id_proy).status_code, 302)
        id_sol = self.solicitud(id_est, id_proy)["id_solicitud"]
        coord = self.personal(f"{sufijo}_coord", "coordinador")
        self.decidir(coord, modalidad, id_sol, "aprobar")
        return cliente, id_est, id_proy, id_sol

    def subir(self, cliente, modalidad, contenido, titulo="Reporte 1", nombre="reporte.pdf"):
        return cliente.post(f"/{modalidad}/reportes/subir", content_type="multipart/form-data",
                            data={"titulo": titulo, "archivo": (io.BytesIO(contenido), nombre),
                                  "csrf_token": self.token(cliente, f"/{modalidad}/reportes")})

    # ================= separación por modalidad =================
    def test_cada_modalidad_muestra_solo_sus_proyectos(self):
        cliente, _, _ = self.estudiante("sep")
        self.proyecto("sep_ss", "servicio_social")
        self.proyecto("sep_res", "residencia")
        ss = cliente.get(f"/{SS}/").get_data(as_text=True)
        res = cliente.get(f"/{RES}/").get_data(as_text=True)
        self.assertIn("prueba_inc2_sep_ss", ss)
        self.assertNotIn("prueba_inc2_sep_res", ss)
        self.assertIn("prueba_inc2_sep_res", res)
        self.assertNotIn("prueba_inc2_sep_ss", res)

    # ================= postulaciones (RF-12, RF-13, RF-14) =================
    def test_estudiante_se_postula_y_queda_enviada_con_historial(self):
        cliente, _, id_est = self.estudiante("p1")
        id_proy = self.proyecto("p1")
        self.assertEqual(self.postular(cliente, SS, id_proy).status_code, 302)
        s = self.solicitud(id_est, id_proy)
        self.assertEqual(s["estado"], "enviada")
        hist = self.consulta("SELECT COUNT(*) AS n, MIN(estado_nuevo) AS e FROM historial_estados "
                             "WHERE id_solicitud=%s", (s["id_solicitud"],))
        self.assertEqual((hist["n"], hist["e"]), (1, "enviada"))
        pagina = cliente.get(f"/{SS}/").get_data(as_text=True)
        self.assertIn("Mis postulaciones", pagina)
        self.assertEqual(cliente.get(f"/{SS}/postulaciones/{s['id_solicitud']}").status_code, 200)

    def test_postulacion_duplicada_o_a_proyecto_de_otra_modalidad_se_rechaza(self):
        cliente, _, id_est = self.estudiante("p2")
        id_ss, id_res = self.proyecto("p2_ss"), self.proyecto("p2_res", "residencia")
        self.postular(cliente, SS, id_ss)
        self.postular(cliente, SS, id_ss)                       # duplicada
        self.assertEqual(self.consulta("SELECT COUNT(*) AS n FROM solicitudes WHERE id_estudiante=%s",
                                       (id_est,))["n"], 1)
        self.postular(cliente, SS, id_res)                      # proyecto de residencias por la URL de servicio social
        self.postular(cliente, RES, id_ss)                      # y al revés
        self.assertIsNone(self.solicitud(id_est, id_res))
        self.assertEqual(self.consulta("SELECT COUNT(*) AS n FROM solicitudes WHERE id_estudiante=%s",
                                       (id_est,))["n"], 1)

    def test_no_se_postula_a_proyectos_cerrados_ni_sin_lugares(self):
        cliente, _, id_est = self.estudiante("p3")
        cerrado = self.proyecto("p3_cerrado", estado="cerrado")
        self.postular(cliente, SS, cerrado)
        self.assertIsNone(self.solicitud(id_est, cerrado))
        _, _, _, _ = self.aprobada("p3_lleno")                  # ocupa el único lugar de su proyecto
        lleno = self.consulta("SELECT id_proyecto FROM proyectos WHERE titulo='prueba_inc2_p3_lleno'")["id_proyecto"]
        self.postular(cliente, SS, lleno)
        self.assertIsNone(self.solicitud(id_est, lleno))

    def test_solo_los_estudiantes_pueden_postular(self):
        id_proy = self.proyecto("p4")
        for rol in ("coordinador", "personal_administrativo", "jefe_carrera"):
            with self.subTest(rol=rol):
                cliente = self.personal(f"p4_{rol}", rol)
                datos = {"csrf_token": self.token(cliente, f"/{SS}/")}
                self.assertEqual(cliente.post(f"/{SS}/proyectos/{id_proy}/postular", data=datos).status_code, 403)

    def test_estudiante_no_ve_ni_cancela_postulaciones_ajenas(self):
        a, _, id_a = self.estudiante("p5_a")
        b, _, _ = self.estudiante("p5_b")
        id_proy = self.proyecto("p5")
        self.postular(a, SS, id_proy)
        id_sol = self.solicitud(id_a, id_proy)["id_solicitud"]
        self.assertEqual(b.get(f"/{SS}/postulaciones/{id_sol}").status_code, 403)
        datos = {"csrf_token": self.token(b, f"/{SS}/")}
        self.assertEqual(b.post(f"/{SS}/postulaciones/{id_sol}/cancelar", data=datos).status_code, 403)
        self.assertEqual(self.solicitud(id_a, id_proy)["estado"], "enviada")

    def test_estudiante_cancela_su_postulacion_una_sola_vez(self):
        cliente, _, id_est = self.estudiante("p6")
        id_proy = self.proyecto("p6")
        self.postular(cliente, SS, id_proy)
        id_sol = self.solicitud(id_est, id_proy)["id_solicitud"]
        ruta = f"/{SS}/postulaciones/{id_sol}/cancelar"
        for _ in range(2):
            cliente.post(ruta, data={"csrf_token": self.token(cliente, f"/{SS}/")})
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "cancelada")
        n = self.consulta("SELECT COUNT(*) AS n FROM historial_estados WHERE id_solicitud=%s", (id_sol,))["n"]
        self.assertEqual(n, 2)                                   # enviada + cancelada (el segundo intento no escribe)

    # ================= decisión del coordinador (RF-15, RF-16) =================
    def test_coordinador_revisa_aprueba_y_se_crea_la_asignacion(self):
        cliente, _, id_est = self.estudiante("d1")
        id_proy = self.proyecto("d1")
        self.postular(cliente, SS, id_proy)
        id_sol = self.solicitud(id_est, id_proy)["id_solicitud"]
        coord = self.personal("d1_coord", "coordinador")
        self.assertIn("Aprobar y asignar", coord.get(f"/{SS}/postulaciones/{id_sol}").get_data(as_text=True))
        self.decidir(coord, SS, id_sol, "revision")
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "en_revision")
        self.decidir(coord, SS, id_sol, "aprobar", "Cumple los requisitos")
        s = self.solicitud(id_est, id_proy)
        self.assertEqual(s["estado"], "aprobada")
        self.assertIsNotNone(s["id_revisor"])
        asig = self.consulta("SELECT estado, id_proyecto FROM asignaciones WHERE id_solicitud=%s", (id_sol,))
        self.assertEqual((asig["estado"], asig["id_proyecto"]), ("activa", id_proy))
        estados = self.consulta("SELECT GROUP_CONCAT(estado_nuevo ORDER BY id_historial) AS e FROM "
                                "historial_estados WHERE id_solicitud=%s", (id_sol,))["e"]
        self.assertEqual(estados, "enviada,en_revision,aprobada")
        pagina = cliente.get(f"/{SS}/postulaciones/{id_sol}").get_data(as_text=True)
        self.assertIn("Aprobada", pagina)
        self.assertIn("Cumple los requisitos", pagina)

    def test_rechazar_exige_motivo_y_el_estudiante_lo_ve(self):
        cliente, _, id_est = self.estudiante("d2")
        id_proy = self.proyecto("d2")
        self.postular(cliente, SS, id_proy)
        id_sol = self.solicitud(id_est, id_proy)["id_solicitud"]
        coord = self.personal("d2_coord", "coordinador")
        self.decidir(coord, SS, id_sol, "rechazar", "  ")
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "enviada")
        self.decidir(coord, SS, id_sol, "rechazar", "El perfil no corresponde al proyecto")
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "rechazada")
        self.assertIsNone(self.consulta("SELECT 1 AS x FROM asignaciones WHERE id_solicitud=%s", (id_sol,)))
        self.assertIn("El perfil no corresponde al proyecto",
                      cliente.get(f"/{SS}/postulaciones/{id_sol}").get_data(as_text=True))

    def test_los_estados_finales_no_se_vuelven_a_decidir(self):
        cliente, id_est, id_proy, id_sol = self.aprobada("d3")
        coord = self.personal("d3_otro", "coordinador")
        self.decidir(coord, SS, id_sol, "rechazar", "Intento tardío de cambiar la decisión")
        self.decidir(coord, SS, id_sol, "revision")
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "aprobada")
        cliente.post(f"/{SS}/postulaciones/{id_sol}/cancelar",
                     data={"csrf_token": self.token(cliente, f"/{SS}/")})
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "aprobada")

    def test_jefe_y_personal_consultan_pero_no_deciden(self):
        cliente, _, id_est = self.estudiante("d4")
        id_proy = self.proyecto("d4")
        self.postular(cliente, SS, id_proy)
        id_sol = self.solicitud(id_est, id_proy)["id_solicitud"]
        for rol in ("jefe_carrera", "personal_administrativo"):
            with self.subTest(rol=rol):
                c = self.personal(f"d4_{rol}", rol)
                self.assertEqual(c.get(f"/{SS}/").status_code, 200)
                pagina = c.get(f"/{SS}/postulaciones/{id_sol}").get_data(as_text=True)
                self.assertNotIn("Aprobar y asignar", pagina)
                datos = {"accion": "aprobar", "csrf_token": self.token(c, f"/{SS}/postulaciones/{id_sol}")}
                self.assertEqual(c.post(f"/{SS}/postulaciones/{id_sol}/decision", data=datos).status_code, 403)
        self.assertEqual(self.solicitud(id_est, id_proy)["estado"], "enviada")

    def test_aprobar_respeta_el_cupo_del_proyecto(self):
        id_proy = self.proyecto("d5", cupo=1)
        c1, _, e1 = self.estudiante("d5_a")
        c2, _, e2 = self.estudiante("d5_b")
        self.postular(c1, SS, id_proy)
        self.postular(c2, SS, id_proy)
        s1, s2 = (self.solicitud(e, id_proy)["id_solicitud"] for e in (e1, e2))
        coord = self.personal("d5_coord", "coordinador")
        self.decidir(coord, SS, s1, "aprobar")
        self.decidir(coord, SS, s2, "aprobar")
        self.assertEqual(self.solicitud(e1, id_proy)["estado"], "aprobada")
        self.assertEqual(self.solicitud(e2, id_proy)["estado"], "enviada")   # sin lugar: no se aprueba
        self.assertEqual(self.consulta("SELECT COUNT(*) AS n FROM asignaciones WHERE id_proyecto=%s",
                                       (id_proy,))["n"], 1)

    def test_un_estudiante_no_puede_tener_dos_asignaciones_activas(self):
        cliente, _, id_est = self.estudiante("d6")
        p1, p2 = self.proyecto("d6_a"), self.proyecto("d6_b", "residencia")
        self.postular(cliente, SS, p1)
        self.postular(cliente, RES, p2)                          # postulaciones pendientes en ambas modalidades
        s1, s2 = self.solicitud(id_est, p1)["id_solicitud"], self.solicitud(id_est, p2)["id_solicitud"]
        coord = self.personal("d6_coord", "coordinador")
        self.decidir(coord, SS, s1, "aprobar")
        self.decidir(coord, RES, s2, "aprobar")
        self.assertEqual(self.solicitud(id_est, p2)["estado"], "enviada")
        self.assertEqual(self.consulta("SELECT COUNT(*) AS n FROM asignaciones WHERE id_estudiante=%s "
                                       "AND estado='activa'", (id_est,))["n"], 1)
        # con la asignación activa tampoco puede postularse a proyectos nuevos
        nuevo = self.proyecto("d6_c")
        self.postular(cliente, SS, nuevo)
        self.assertIsNone(self.solicitud(id_est, nuevo))

    # ================= reportes de avance en PDF =================
    def test_sin_asignacion_activa_no_se_pueden_subir_reportes(self):
        cliente, _, id_est = self.estudiante("r1")
        r = self.subir(cliente, SS, pdf_bytes())
        self.assertEqual(r.status_code, 403)
        self.assertIn("necesitas una postulación aprobada", r.get_data(as_text=True))
        self.assertIsNone(self.consulta("SELECT 1 AS x FROM documentos d JOIN solicitudes s USING(id_solicitud) "
                                        "WHERE s.id_estudiante=%s", (id_est,)))

    def test_estudiante_sube_un_pdf_valido_que_queda_pendiente_y_privado(self):
        cliente, id_est, _, id_sol = self.aprobada("r2")
        r = self.subir(cliente, SS, pdf_bytes("contenido"), "Reporte 1: primer mes", "Mi Reporte (final).pdf")
        self.assertEqual(r.status_code, 302)
        d = self.consulta("SELECT * FROM documentos WHERE id_solicitud=%s", (id_sol,))
        self.assertEqual((d["tipo"], d["estado"], d["titulo"]), ("reporte_avance", "pendiente", "Reporte 1: primer mes"))
        self.assertNotIn("static", d["ruta"])
        self.assertNotIn("Mi Reporte", d["ruta"])                # el nombre guardado es aleatorio
        raiz = Path(self.app.config["ALMACENAMIENTO_DIR"])
        self.assertTrue((raiz / d["ruta"]).is_file())
        self.assertEqual(cliente.get("/static/" + d["ruta"]).status_code, 404)  # no se sirve como archivo público
        self.assertIn("Reporte 1: primer mes", cliente.get(f"/{SS}/reportes").get_data(as_text=True))

    def test_la_subida_rechaza_archivos_invalidos_y_no_guarda_nada(self):
        cliente, _, _, id_sol = self.aprobada("r3")
        maximo = Config.REPORTE_MAX_MB * 1024 * 1024
        casos = {
            "texto con extensión pdf": dict(contenido=b"hola, no soy un pdf", nombre="a.pdf"),
            "extensión incorrecta": dict(contenido=pdf_bytes(), nombre="a.exe"),
            "pdf cifrado": dict(contenido=pdf_cifrado(), nombre="a.pdf"),
            "demasiado grande": dict(contenido=b"%PDF-" + b"0" * maximo, nombre="a.pdf"),
            "título corto": dict(contenido=pdf_bytes(), nombre="a.pdf", titulo="ab"),
        }
        for nombre, datos in casos.items():
            with self.subTest(caso=nombre):
                self.assertEqual(self.subir(cliente, SS, **datos).status_code, 400)
        self.assertEqual(self.consulta("SELECT COUNT(*) AS n FROM documentos WHERE id_solicitud=%s", (id_sol,))["n"], 0)
        # un cuerpo todavía mayor lo corta el servidor antes de procesarlo
        enorme = self.subir(cliente, SS, b"%PDF-" + b"0" * (maximo + 2 * 1024 * 1024))
        self.assertEqual(enorme.status_code, 413)
        self.assertEqual(self.consulta("SELECT COUNT(*) AS n FROM documentos WHERE id_solicitud=%s", (id_sol,))["n"], 0)

    def test_quien_puede_descargar_un_reporte(self):
        cliente, _, _, id_sol = self.aprobada("r4")
        self.subir(cliente, SS, pdf_bytes("secreto"))
        id_doc = self.consulta("SELECT id_documento FROM documentos WHERE id_solicitud=%s", (id_sol,))["id_documento"]
        ruta = f"/{SS}/reportes/{id_doc}/descargar"
        r = cliente.get(ruta)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, "application/pdf")
        self.assertTrue(r.data.startswith(b"%PDF-"))
        self.assertEqual(r.headers["X-Content-Type-Options"], "nosniff")
        r.close()
        for rol in ("coordinador", "personal_administrativo"):
            with self.subTest(rol=rol):
                c = self.personal(f"r4_{rol}", rol)
                r = c.get(ruta)
                self.assertEqual(r.status_code, 200)
                r.close()
        otro, _, _ = self.estudiante("r4_otro")
        self.assertEqual(otro.get(ruta).status_code, 403)         # otro estudiante
        for rol in ("jefe_carrera", "administrador", "empresa"):
            with self.subTest(rol=rol):
                self.assertEqual(self.personal(f"r4_{rol}", rol).get(ruta).status_code, 403)
        self.assertEqual(cliente.get(f"/{RES}/reportes/{id_doc}/descargar").status_code, 404)  # otra modalidad

    def test_coordinador_y_personal_revisan_reportes(self):
        cliente, _, _, id_sol = self.aprobada("r5")
        self.subir(cliente, SS, pdf_bytes(), "Reporte A")
        self.subir(cliente, SS, pdf_bytes(), "Reporte B")
        docs = [f["id_documento"] for f in self._todos("SELECT id_documento FROM documentos WHERE id_solicitud=%s "
                                                       "ORDER BY id_documento", (id_sol,))]
        coord = self.personal("r5_revisor", "coordinador")
        self.assertIn("Reporte A", coord.get(f"/{SS}/reportes").get_data(as_text=True))

        def revisar(c, id_doc, accion, obs=""):
            r = c.post(f"/{SS}/reportes/{id_doc}/revision",
                       data={"accion": accion, "observacion": obs, "csrf_token": self.token(c, f"/{SS}/reportes")})
            self.assertEqual(r.status_code, 302)
            return r
        revisar(coord, docs[0], "rechazar", "")                   # sin motivo: no cambia
        self.assertEqual(self.consulta("SELECT estado FROM documentos WHERE id_documento=%s", (docs[0],))["estado"], "pendiente")
        revisar(coord, docs[0], "rechazar", "Falta la firma del asesor")
        personal = self.personal("r5_pers", "personal_administrativo")
        revisar(personal, docs[1], "aceptar", "Completo")
        revisar(coord, docs[1], "rechazar", "Segundo intento sobre un reporte ya revisado")
        estados = [self.consulta("SELECT estado FROM documentos WHERE id_documento=%s", (d,))["estado"] for d in docs]
        self.assertEqual(estados, ["rechazado", "aceptado"])      # la segunda revisión no cambia lo ya resuelto
        pagina = cliente.get(f"/{SS}/reportes").get_data(as_text=True)
        self.assertIn("Falta la firma del asesor", pagina)
        self.assertIn("Rechazado", pagina)
        # el jefe de carrera no revisa
        jefe = self.personal("r5_jefe", "jefe_carrera")
        self.assertEqual(jefe.get(f"/{SS}/reportes").status_code, 403)

    def _todos(self, sql, params=()):
        cur = self.db.cursor(dictionary=True)
        cur.execute(sql, params)
        filas = cur.fetchall()
        cur.close()
        return filas

    def test_los_reportes_se_listan_por_modalidad(self):
        c_ss, _, _, _ = self.aprobada("r6_ss")
        c_res, _, _, _ = self.aprobada("r6_res", RES, "residencia")
        self.subir(c_ss, SS, pdf_bytes(), "Informe de servicio social")
        self.subir(c_res, RES, pdf_bytes(), "Informe de residencias")
        coord = self.personal("r6_coord", "coordinador")
        ss = coord.get(f"/{SS}/reportes").get_data(as_text=True)
        res = coord.get(f"/{RES}/reportes").get_data(as_text=True)
        self.assertIn("Informe de servicio social", ss)
        self.assertNotIn("Informe de residencias", ss)
        self.assertIn("Informe de residencias", res)
        self.assertNotIn("Informe de servicio social", res)

    # ================= interfaz por rol =================
    def test_el_menu_de_cada_rol_solo_enlaza_paginas_permitidas(self):
        """Cada enlace del menú lateral debe abrir (200) para ese rol: sin enlaces rotos ni prohibidos."""
        cuentas = {rol: self.entrar(self.crear_usuario(f"ui_{rol}", rol)) for rol in
                   ("coordinador", "jefe_carrera", "personal_administrativo", "administrador", "empresa")}
        cuentas["estudiante"] = self.estudiante("ui_est")[0]
        esperado = {"estudiante": {"Servicio social", "Residencias profesionales", "Mi perfil"},
                    "coordinador": {"Servicio social", "Residencias profesionales", "Estudiantes", "Empresas"},
                    "jefe_carrera": {"Servicio social", "Residencias profesionales", "Estudiantes"},
                    "personal_administrativo": {"Servicio social", "Estudiantes", "Empresas"},
                    "administrador": {"Cuentas de usuario", "Empresas"},
                    "empresa": set()}
        for rol, cliente in cuentas.items():
            with self.subTest(rol=rol):
                panel = cliente.get("/panel")
                self.assertEqual(panel.status_code, 200)
                html = panel.get_data(as_text=True)
                enlaces = re.findall(r'class="menu-item[^"]*" href="([^"]+)"', html)
                self.assertGreaterEqual(len(enlaces), 2)
                for url in enlaces:
                    r = cliente.get(url)
                    self.assertEqual(r.status_code, 200, f"{rol} -> {url}")
                    r.close()
                for texto in esperado[rol]:
                    self.assertIn(texto, html)

    def test_el_panel_muestra_las_tarjetas_de_cada_rol(self):
        est, _, _ = self.estudiante("pan_est")
        html = est.get("/panel").get_data(as_text=True)
        self.assertIn("Sin asignación", html)
        coord = self.personal("pan_coord", "coordinador").get("/panel").get_data(as_text=True)
        self.assertIn("por revisar", coord)
        self.assertIn("pendientes de revisión", coord)
        adm = self.personal("pan_adm", "administrador").get("/panel").get_data(as_text=True)
        self.assertIn("Cuentas activas", adm)
        emp = self.personal("pan_emp", "empresa").get("/panel").get_data(as_text=True)
        self.assertIn("no tiene funciones disponibles", emp)

    def test_las_paginas_usan_recursos_locales_y_el_logo_o_su_marcador(self):
        html = self.personal("rec_coord", "coordinador").get("/panel").get_data(as_text=True)
        for local in ("vendor/bootstrap/bootstrap.min.css", "vendor/bootstrap-icons/bootstrap-icons.min.css",
                      "css/sigser.css", "vendor/bootstrap/bootstrap.bundle.min.js"):
            self.assertIn(local, html)
        for externo in ("cdn.jsdelivr.net", "https://", "http://"):
            self.assertNotIn(externo, html)
        self.assertTrue("marca-logo" in html or "marca-sigla" in html)

    def test_la_decision_registra_en_bitacora_sin_errores_del_servidor(self):
        """Regresión: registrar la decisión llegó a fallar con TypeError (500) después de guardarla."""
        cliente, _, id_est = self.estudiante("b0")
        id_proy = self.proyecto("b0")
        self.postular(cliente, SS, id_proy)
        id_sol = self.solicitud(id_est, id_proy)["id_solicitud"]
        coord = self.personal("b0_coord", "coordinador")
        for accion, obs in (("revision", ""), ("rechazar", "Motivo suficiente de rechazo")):
            self.assertEqual(self.decidir(coord, SS, id_sol, accion, obs).status_code, 302)
        pagina = coord.get(f"/{SS}/postulaciones/{id_sol}").get_data(as_text=True)
        self.assertIn("Postulación rechazada", pagina)   # el mensaje de confirmación sí llega al usuario

    def test_la_bitacora_registra_postulaciones_decisiones_y_reportes(self):
        cliente, _, _, id_sol = self.aprobada("b1")
        self.subir(cliente, SS, pdf_bytes("contenido-confidencial-xyz"))
        id_doc = self.consulta("SELECT id_documento FROM documentos WHERE id_solicitud=%s", (id_sol,))["id_documento"]
        cliente.get(f"/{SS}/reportes/{id_doc}/descargar").close()
        texto = (Path(Config.LOG_DIR) / "sigser.log").read_text(encoding="utf-8")
        for evento in ("postulacion_creada", "postulacion_decision", "reporte_subido", "reporte_descargado"):
            self.assertIn(evento, texto)
        self.assertNotIn("contenido-confidencial-xyz", texto)


if __name__ == "__main__":
    unittest.main()
