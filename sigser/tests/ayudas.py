"""Utilidades compartidas por las pruebas. Importar este módulo PRIMERO: prepara el entorno."""
import io
import itertools
import os
import re
import tempfile
import unittest

import mysql.connector
from dotenv import load_dotenv

load_dotenv()  # primero el .env real (si existe), para no pisar DB_USER, DB_NAME, etc.
os.environ.setdefault("SECRET_KEY", "clave-solo-para-pruebas")
os.environ.setdefault("DB_USER", "sigser_app")
# Las pruebas escriben su bitácora en una carpeta temporal, no en logs/
os.environ.setdefault("LOG_DIR", tempfile.mkdtemp(prefix="sigser_logs_"))
os.environ.setdefault("ALMACENAMIENTO_DIR", tempfile.mkdtemp(prefix="sigser_alm_"))

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402
from app.servicios.seguridad import hash_password  # noqa: E402

CON_BD = (os.getenv("SIGSER_PRUEBAS_BD") == "1"
          and Config.DB_CONFIG["database"].endswith("_test"))
MOTIVO_SIN_BD = ("Pruebas con MySQL desactivadas: define SIGSER_PRUEBAS_BD=1 y "
                 "DB_NAME con un nombre que termine en _test")
CLAVE = "Clave12345"
_contador_control = itertools.count(1)


def pdf_bytes(texto="Reporte de avance"):
    """PDF válido de una página, generado con reportlab."""
    from reportlab.pdfgen import canvas
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 750, texto)
    pdf.save()
    return buffer.getvalue()


def pdf_cifrado():
    """PDF protegido con contraseña (debe ser rechazado)."""
    from pypdf import PdfReader, PdfWriter
    escritor = PdfWriter()
    escritor.append(PdfReader(io.BytesIO(pdf_bytes())))
    escritor.encrypt("clave-del-pdf")
    salida = io.BytesIO()
    escritor.write(salida)
    return salida.getvalue()


class BaseConBD(unittest.TestCase):
    """Base para pruebas con MySQL real (base *_test). Limpia lo que crea."""

    PREFIJOS = ("prueba_inc0_", "prueba_inc1_", "prueba_inc2_")
    PREFIJO = "prueba_inc1_"

    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.db = mysql.connector.connect(autocommit=True, **Config.DB_CONFIG)
        cur = cls.db.cursor()
        cur.execute("SELECT COUNT(*) FROM information_schema.columns WHERE table_schema = DATABASE() "
                    "AND table_name = 'usuarios' AND column_name = 'nombre_usuario'")
        if cur.fetchone()[0] != 1:
            raise RuntimeError("La base de pruebas no tiene aplicadas las migraciones. "
                               "Ejecuta: python scripts/migrar.py --aplicar (con DB_NAME=..._test)")
        cur.close()

    @classmethod
    def tearDownClass(cls):
        cls._limpiar()
        cls.db.close()
        # Vigilancia: ninguna prueba debe haber provocado una excepción no controlada (error 500)
        from pathlib import Path
        bitacora = Path(Config.LOG_DIR) / "sigser.log"
        if bitacora.exists():
            errores = [l for l in bitacora.read_text(encoding="utf-8").splitlines() if "Exception on" in l]
            if errores:
                raise AssertionError("Errores 500 durante las pruebas: " + " || ".join(errores[:3]))

    @classmethod
    def _limpiar(cls):
        cur = cls.db.cursor()
        for pref in cls.PREFIJOS:
            cur.execute("""SELECT s.id_solicitud FROM solicitudes s
                           JOIN estudiantes e ON e.id_estudiante = s.id_estudiante
                           JOIN usuarios u ON u.id_usuario = e.id_usuario WHERE u.correo LIKE %s""", (pref + "%",))
            ids = [fila[0] for fila in cur.fetchall()]
            if ids:
                marcas = ",".join(["%s"] * len(ids))
                for tabla in ("observaciones", "documentos", "historial_estados", "asignaciones"):
                    cur.execute(f"DELETE FROM {tabla} WHERE id_solicitud IN ({marcas})", ids)
                cur.execute(f"DELETE FROM solicitudes WHERE id_solicitud IN ({marcas})", ids)
            cur.execute("DELETE e FROM estudiantes e JOIN usuarios u ON u.id_usuario=e.id_usuario "
                        "WHERE u.correo LIKE %s", (pref + "%",))
            cur.execute("DELETE FROM usuarios WHERE correo LIKE %s", (pref + "%",))
        cur.execute("DELETE FROM proyectos WHERE titulo LIKE 'prueba_inc2_%'")
        cur.execute("DELETE FROM empresas WHERE razon_social LIKE 'prueba_inc2_%'")
        cur.execute("DELETE FROM schema_migraciones WHERE version = '999_prueba_temporal.sql'")
        cur.close()

    # ---- datos de apoyo ----
    def consulta(self, sql, params=()):
        cur = self.db.cursor(dictionary=True)
        cur.execute(sql, params)
        fila = cur.fetchone()
        cur.close()
        return fila

    def ejecutar(self, sql, params=()):
        cur = self.db.cursor()
        cur.execute(sql, params)
        cur.close()

    def insertar(self, sql, params=()):
        cur = self.db.cursor()
        cur.execute(sql, params)
        nuevo = cur.lastrowid
        cur.close()
        return nuevo

    def nuevo_control(self):
        return f"9997{next(_contador_control):04d}"

    def crear_empresa(self, sufijo):
        return self.insertar("INSERT INTO empresas (razon_social) VALUES (%s)", (f"prueba_inc2_emp_{sufijo}",))

    def crear_proyecto(self, id_empresa, tipo, sufijo, cupo=1, estado="abierto"):
        return self.insertar(
            """INSERT INTO proyectos (id_empresa, tipo, titulo, descripcion, cupo, horas_requeridas, estado)
               VALUES (%s, %s, %s, 'Descripción de prueba', %s, 480, %s)""",
            (id_empresa, tipo, f"prueba_inc2_{sufijo}", cupo, estado))

    def crear_usuario(self, sufijo, rol, activo=True, password=CLAVE, nombre_usuario=None,
                      debe_cambiar=False):
        correo = f"{self.PREFIJO}{sufijo}@prueba.mx"
        id_rol = self.consulta("SELECT id_rol FROM roles WHERE nombre=%s", (rol,))["id_rol"]
        cur = self.db.cursor()
        cur.execute("""INSERT INTO usuarios (id_rol, correo, nombre_usuario, password_hash, nombre,
                                             activo, debe_cambiar_password)
                       VALUES (%s,%s,%s,%s,%s,%s,%s)""",
                    (id_rol, correo, nombre_usuario, hash_password(password), f"Usuario {sufijo}",
                     activo, debe_cambiar))
        cur.close()
        return correo

    def crear_estudiante(self, sufijo, num_control, password=CLAVE, debe_cambiar=False):
        correo = self.crear_usuario(sufijo, "estudiante", password=password, debe_cambiar=debe_cambiar)
        id_usuario = self.consulta("SELECT id_usuario FROM usuarios WHERE correo=%s", (correo,))["id_usuario"]
        self.ejecutar("""INSERT INTO estudiantes (id_usuario, num_control, carrera, semestre)
                         VALUES (%s,%s,'Sistemas',9)""", (id_usuario, num_control))
        id_est = self.consulta("SELECT id_estudiante FROM estudiantes WHERE id_usuario=%s",
                               (id_usuario,))["id_estudiante"]
        return correo, id_est

    # ---- navegación ----
    def token(self, cliente, ruta):
        pagina = cliente.get(ruta).get_data(as_text=True)
        return re.search(r'name="csrf_token" value="([^"]+)"', pagina).group(1)

    def login(self, identificador, password=CLAVE):
        cliente = self.app.test_client()
        r = cliente.post("/login", data={"identificador": identificador, "password": password,
                                         "csrf_token": self.token(cliente, "/login")})
        return cliente, r

    def entrar(self, identificador, password=CLAVE):
        """Login que debe funcionar; devuelve solo el cliente."""
        cliente, r = self.login(identificador, password)
        self.assertEqual(r.status_code, 302, f"No se pudo iniciar sesión como {identificador}")
        return cliente
