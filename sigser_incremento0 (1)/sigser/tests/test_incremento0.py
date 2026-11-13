"""Pruebas del Incremento 0 (estructura, permisos por rol, CSRF, migraciones, respaldo y línea base).

Ejecutar todo lo que no requiere base de datos:
    python -m unittest discover -s tests -v

Incluir las pruebas con MySQL (SOLO contra una base de pruebas cuyo nombre termine en _test):
    SIGSER_PRUEBAS_BD=1 DB_NAME=sigser_test python -m unittest discover -s tests -v
(En Windows PowerShell: $env:SIGSER_PRUEBAS_BD="1"; $env:DB_NAME="sigser_test")
"""
import os
import re
import tempfile
import unittest
from pathlib import Path

import mysql.connector
from dotenv import load_dotenv

# Variables mínimas para poder importar la app (antes de importar app.config)
load_dotenv()  # primero el .env real, para no pisar DB_USER / DB_NAME
os.environ.setdefault("SECRET_KEY", "clave-solo-para-pruebas")
os.environ.setdefault("DB_USER", "sigser_app")

from app import create_app
from app.config import Config
from app.datos import migraciones
from app.datos.respaldo import respaldar
from app.servicios.seguridad import hash_password

CON_BD = (os.getenv("SIGSER_PRUEBAS_BD") == "1"
          and Config.DB_CONFIG["database"].endswith("_test"))
MOTIVO_SIN_BD = ("Pruebas con MySQL desactivadas: define SIGSER_PRUEBAS_BD=1 y "
                 "DB_NAME con un nombre que termine en _test")

RUTAS_ESPERADAS = {
    "auth.login", "auth.logout", "auth.panel", "auth.usuarios",
    "estudiantes.lista", "estudiantes.nuevo", "estudiantes.editar", "estudiantes.estado",
    "empresas.lista", "empresas.nueva", "empresas.editar",
    "proyectos.lista", "proyectos.nuevo", "proyectos.editar", "proyectos.estado",
}


class PruebasSinBD(unittest.TestCase):
    """No usan MySQL."""

    def setUp(self):
        self.app = create_app()
        self.cliente = self.app.test_client()

    def test_app_registra_todas_las_rutas_de_los_modulos_1_y_2(self):
        registradas = {r.endpoint for r in self.app.url_map.iter_rules()}
        self.assertTrue(RUTAS_ESPERADAS.issubset(registradas), RUTAS_ESPERADAS - registradas)

    def test_config_seguridad_por_defecto(self):
        self.assertTrue(self.app.config["SESSION_COOKIE_HTTPONLY"])
        self.assertEqual(self.app.config["SESSION_COOKIE_SAMESITE"], "Lax")
        # Por omisión (sin FLASK_DEBUG=1) el modo debug debe estar apagado
        if os.getenv("FLASK_DEBUG", "0") not in ("1", "true"):
            self.assertFalse(Config.DEBUG)

    def test_rutas_protegidas_redirigen_a_login_sin_sesion(self):
        for ruta in ["/panel", "/empresas/", "/estudiantes/", "/proyectos/", "/admin/usuarios"]:
            with self.subTest(ruta=ruta):
                r = self.cliente.get(ruta)
                self.assertEqual(r.status_code, 302)
                self.assertIn("/login", r.headers["Location"])

    def test_post_sin_token_csrf_es_rechazado(self):
        self.assertEqual(self.cliente.post("/proyectos/1/estado").status_code, 400)
        self.assertEqual(self.cliente.post("/login", data={"correo": "a@b.mx", "password": "x"}).status_code, 400)

    def test_login_muestra_formulario(self):
        self.assertEqual(self.cliente.get("/login").status_code, 200)

    def test_estudiante_recibe_403_en_rutas_de_gestion(self):
        with self.cliente.session_transaction() as s:
            s.update(id_usuario=1, nombre="Prueba", rol="estudiante")
        for ruta in ["/estudiantes/", "/estudiantes/nuevo", "/empresas/", "/empresas/nueva",
                     "/proyectos/nuevo", "/admin/usuarios"]:
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.get(ruta).status_code, 403)

    def test_coordinador_no_entra_a_gestion_de_usuarios(self):
        with self.cliente.session_transaction() as s:
            s.update(id_usuario=1, nombre="Prueba", rol="coordinador")
        self.assertEqual(self.cliente.get("/admin/usuarios").status_code, 403)

    def test_hash_de_contrasena_es_bcrypt_y_no_texto_plano(self):
        h = hash_password("MiClave123")
        self.assertNotIn("MiClave123", h)
        self.assertTrue(h.startswith("$2"))

    # --- migraciones: lógica pura ---
    def test_dividir_sentencias_modo_simple_ignora_comentarios(self):
        sql = "-- comentario\nCREATE TABLE a (x INT);\n-- otro\nINSERT INTO a VALUES (1);\n"
        self.assertEqual(migraciones.dividir_sentencias(sql),
                         ["CREATE TABLE a (x INT)", "INSERT INTO a VALUES (1)"])

    def test_dividir_sentencias_con_separador_conserva_cuerpo_de_trigger(self):
        sql = ("CREATE TABLE a (x INT);\n-- @@\n"
               "CREATE TRIGGER t BEFORE INSERT ON a FOR EACH ROW\nBEGIN\n  SET NEW.x = 1;\nEND\n-- @@\n")
        partes = migraciones.dividir_sentencias(sql)
        self.assertEqual(len(partes), 2)
        self.assertIn("SET NEW.x = 1;", partes[1])

    def test_listar_archivos_ordena_e_ignora_nombres_invalidos(self):
        with tempfile.TemporaryDirectory() as d:
            for nombre in ["002_b.sql", "000_a.sql", "001_x.sql", "notas.sql", "01_mal.sql"]:
                (Path(d) / nombre).write_text("DO 0;")
            self.assertEqual([p.name for p in migraciones.listar_archivos(d)],
                             ["000_a.sql", "001_x.sql", "002_b.sql"])

    # --- recursos estáticos y librerías de PDF ---
    def test_bootstrap_se_sirve_localmente_y_las_paginas_no_usan_cdn(self):
        r = self.cliente.get("/static/vendor/bootstrap/bootstrap.min.css")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Bootstrap", r.data[:200])
        r.close()
        html = self.cliente.get("/login").get_data(as_text=True)
        self.assertIn("vendor/bootstrap/bootstrap.min.css", html)
        self.assertNotIn("cdn.jsdelivr.net", html)

    def test_reportlab_genera_pdf_y_pypdf_lo_lee(self):
        """Comprobación de que las librerías de PDF autorizadas funcionan juntas."""
        import io
        from pypdf import PdfReader
        from reportlab.pdfgen import canvas
        buffer = io.BytesIO()
        pdf = canvas.Canvas(buffer)
        pdf.drawString(72, 750, "Prueba SIGSER")
        pdf.save()
        buffer.seek(0)
        lector = PdfReader(buffer)
        self.assertEqual(len(lector.pages), 1)
        self.assertIn("Prueba SIGSER", lector.pages[0].extract_text())

    def test_migracion_linea_base_existe_y_es_valida(self):
        nombres = [p.name for p in migraciones.listar_archivos()]
        self.assertIn("000_linea_base.sql", nombres)


@unittest.skipUnless(CON_BD, MOTIVO_SIN_BD)
class PruebasConBD(unittest.TestCase):
    """Usan MySQL real (base *_test). Limpian los datos que crean."""

    PREFIJO = "prueba_inc0_"

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.db = mysql.connector.connect(**Config.DB_CONFIG)

    @classmethod
    def tearDownClass(cls):
        cls._limpiar()
        cls.db.close()

    @classmethod
    def _limpiar(cls):
        cur = cls.db.cursor()
        cur.execute("DELETE e FROM estudiantes e JOIN usuarios u ON u.id_usuario=e.id_usuario "
                    "WHERE u.correo LIKE %s", (cls.PREFIJO + "%",))
        cur.execute("DELETE FROM usuarios WHERE correo LIKE %s", (cls.PREFIJO + "%",))
        cur.execute("DELETE FROM schema_migraciones WHERE version = '999_prueba_temporal.sql'")
        cls.db.commit()
        cur.close()

    def _crear_usuario(self, sufijo, rol, activo=True, password="Clave12345"):
        correo = f"{self.PREFIJO}{sufijo}@prueba.mx"
        cur = self.db.cursor()
        cur.execute("SELECT id_rol FROM roles WHERE nombre=%s", (rol,))
        id_rol = cur.fetchone()[0]
        cur.execute("INSERT INTO usuarios (id_rol, correo, password_hash, nombre, activo) "
                    "VALUES (%s,%s,%s,%s,%s)",
                    (id_rol, correo, hash_password(password), f"Usuario {sufijo}", activo))
        self.db.commit()
        cur.close()
        return correo

    def _login(self, correo, password="Clave12345"):
        cliente = self.app.test_client()
        pagina = cliente.get("/login").get_data(as_text=True)
        token = re.search(r'name="csrf_token" value="([^"]+)"', pagina).group(1)
        r = cliente.post("/login", data={"correo": correo, "password": password, "csrf_token": token})
        return cliente, r

    def _token(self, cliente, ruta):
        pagina = cliente.get(ruta).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', pagina).group(1)

    def test_login_correcto_redirige_al_panel_y_guarda_rol(self):
        correo = self._crear_usuario("coord1", "coordinador")
        cliente, r = self._login(correo)
        self.assertEqual(r.status_code, 302)
        with cliente.session_transaction() as s:
            self.assertEqual(s["rol"], "coordinador")

    def test_login_con_contrasena_incorrecta_da_401(self):
        correo = self._crear_usuario("coord2", "coordinador")
        _, r = self._login(correo, password="otra-clave")
        self.assertEqual(r.status_code, 401)

    def test_cuenta_desactivada_no_puede_entrar(self):
        correo = self._crear_usuario("inactivo", "estudiante", activo=False)
        _, r = self._login(correo)
        self.assertEqual(r.status_code, 401)

    def test_estudiante_autenticado_recibe_403_en_gestion(self):
        correo = self._crear_usuario("est1", "estudiante")
        cliente, _ = self._login(correo)
        self.assertEqual(cliente.get("/estudiantes/").status_code, 403)

    def test_coordinador_registra_estudiante_y_lo_desactiva(self):
        correo = self._crear_usuario("coord3", "coordinador")
        cliente, _ = self._login(correo)
        self.assertEqual(cliente.get("/estudiantes/").status_code, 200)
        datos = {"nombre": "Alumno Prueba", "correo": f"{self.PREFIJO}alumno@prueba.mx",
                 "num_control": "99990001", "carrera": "Sistemas", "semestre": "9",
                 "telefono": "", "password": "Temporal123",
                 "csrf_token": self._token(cliente, "/estudiantes/nuevo")}
        r = cliente.post("/estudiantes/nuevo", data=datos)
        self.assertEqual(r.status_code, 302)
        cur = self.db.cursor()
        cur.execute("SELECT e.id_estudiante, u.activo FROM estudiantes e JOIN usuarios u "
                    "ON u.id_usuario=e.id_usuario WHERE e.num_control='99990001'")
        id_est, activo = cur.fetchone()
        self.assertTrue(activo)
        r = cliente.post(f"/estudiantes/{id_est}/estado",
                         data={"csrf_token": self._token(cliente, "/estudiantes/")})
        self.assertEqual(r.status_code, 302)
        self.db.commit()  # refresca la vista de la transacción
        cur.execute("SELECT u.activo FROM estudiantes e JOIN usuarios u ON u.id_usuario=e.id_usuario "
                    "WHERE e.id_estudiante=%s", (id_est,))
        self.assertFalse(cur.fetchone()[0])
        cur.close()

    def test_estudiante_duplicado_por_numero_de_control_es_rechazado(self):
        correo = self._crear_usuario("coord4", "coordinador")
        cliente, _ = self._login(correo)
        base = {"nombre": "Alumno Uno", "carrera": "Sistemas", "semestre": "9", "telefono": "",
                "password": "Temporal123", "num_control": "99990002"}
        for sufijo, esperado in (("a", 302), ("b", 400)):
            datos = dict(base, correo=f"{self.PREFIJO}dup_{sufijo}@prueba.mx",
                         csrf_token=self._token(cliente, "/estudiantes/nuevo"))
            self.assertEqual(cliente.post("/estudiantes/nuevo", data=datos).status_code, esperado)

    # --- migraciones y respaldo contra MySQL real ---
    def test_migraciones_pendientes_aplicar_y_no_repetir(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "999_prueba_temporal.sql").write_text("-- prueba\nDO 0;\n")
            pendientes = migraciones.pendientes(self.db, d)
            self.assertEqual([p.name for p in pendientes], ["999_prueba_temporal.sql"])
            migraciones.aplicar(self.db, pendientes[0])
            self.assertEqual(migraciones.pendientes(self.db, d), [])

    def test_respaldo_genera_archivo_con_el_esquema(self):
        ruta = respaldar(Config.DB_CONFIG, etiqueta="prueba")
        try:
            self.assertTrue(ruta.exists() and ruta.stat().st_size > 0)
            self.assertIn("CREATE TABLE `usuarios`", ruta.read_text(encoding="utf-8"))
        finally:
            ruta.unlink(missing_ok=True)


if __name__ == "__main__":
    unittest.main()
