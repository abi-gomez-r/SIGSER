"""Pruebas del Incremento 1: autenticación y usuarios (RF-01 a RF-04, RNF-01 a RNF-04).

Sin base de datos:   python -m pytest
Con MySQL (_test):   SIGSER_PRUEBAS_BD=1 DB_NAME=sigser_test python -m pytest
La base de pruebas debe tener las migraciones aplicadas (scripts/migrar.py --aplicar).
"""
import unittest
from pathlib import Path

from ayudas import CLAVE, CON_BD, MOTIVO_SIN_BD, BaseConBD
from app import create_app
from app.config import Config
from app.rutas.auth import MENSAJE_LOGIN
from app.servicios.usuarios import ROLES_ASIGNABLES, puede_gestionar_cuenta, validar_cuenta
from app.servicios.validacion import NOMBRE_USUARIO_RE, errores_password


class PruebasSinBD(unittest.TestCase):
    """No usan MySQL."""

    def setUp(self):
        self.app = create_app()
        self.cliente = self.app.test_client()

    def _como(self, rol):
        with self.cliente.session_transaction() as s:
            s.update(id_usuario=1, nombre="Prueba", rol=rol)

    def test_login_pide_un_identificador_flexible(self):
        html = self.cliente.get("/login").get_data(as_text=True)
        self.assertIn('name="identificador"', html)
        self.assertIn("Número de control, usuario o correo", html)

    def test_nombre_de_usuario_valido_e_invalido(self):
        for bueno in ("abi", "abi.ramirez", "coord_01", "a-b-c"):
            self.assertTrue(NOMBRE_USUARIO_RE.match(bueno), bueno)
        # No puede parecerse a un número de control (8 dígitos), a un correo ni tener espacios
        for malo in ("12345678", "ab", "con espacio", "a@b.mx", "Mayuscula", "1abc"):
            self.assertFalse(NOMBRE_USUARIO_RE.match(malo), malo)

    def test_reglas_de_contrasena(self):
        self.assertEqual(errores_password("Clave12345"), [])
        self.assertTrue(errores_password("corta"))
        self.assertTrue(errores_password("x" * 73))      # bcrypt solo usa 72 bytes
        self.assertTrue(errores_password("ñ" * 40))      # 80 bytes en UTF-8

    def test_quien_puede_gestionar_que_cuentas(self):
        self.assertTrue(puede_gestionar_cuenta("administrador", "coordinador"))
        self.assertTrue(puede_gestionar_cuenta("administrador", "estudiante"))
        self.assertTrue(puede_gestionar_cuenta("personal_administrativo", "estudiante"))
        self.assertFalse(puede_gestionar_cuenta("personal_administrativo", "coordinador"))
        for rol in ("coordinador", "jefe_carrera", "estudiante", "empresa"):
            self.assertFalse(puede_gestionar_cuenta(rol, "estudiante"), rol)

    def test_roles_asignables_no_incluyen_estudiante_ni_asesor(self):
        self.assertNotIn("estudiante", ROLES_ASIGNABLES)
        self.assertNotIn("asesor", ROLES_ASIGNABLES)
        self.assertIn("personal_administrativo", ROLES_ASIGNABLES)
        self.assertIn("jefe_carrera", ROLES_ASIGNABLES)

    def test_rutas_denegadas_por_rol_sin_consultar_la_base(self):
        """Permisos verificados en el servidor (RNF-02), no solo ocultando botones."""
        denegadas = {
            "administrador": ["/estudiantes/", "/estudiantes/nuevo", "/estudiantes/1/editar", "/estudiantes/1"],
            "personal_administrativo": ["/admin/usuarios", "/admin/usuarios/nuevo",
                                        "/admin/usuarios/1/editar", "/estudiantes/mi-perfil"],
            "coordinador": ["/estudiantes/nuevo", "/estudiantes/1/editar", "/estudiantes/1/password",
                            "/admin/usuarios", "/estudiantes/mi-perfil"],
            "jefe_carrera": ["/estudiantes/nuevo", "/estudiantes/1/editar", "/estudiantes/1/password",
                             "/admin/usuarios"],
            "estudiante": ["/estudiantes/", "/estudiantes/nuevo", "/estudiantes/1/editar",
                           "/admin/usuarios", "/admin/usuarios/1/password"],
            "empresa": ["/estudiantes/", "/estudiantes/1", "/estudiantes/mi-perfil", "/admin/usuarios"],
        }
        for rol, rutas in denegadas.items():
            for ruta in rutas:
                with self.subTest(rol=rol, ruta=ruta):
                    self._como(rol)
                    self.assertEqual(self.cliente.get(ruta).status_code, 403)

    def test_posts_de_cuenta_sin_token_csrf_son_rechazados(self):
        for ruta in ("/cuenta/password", "/admin/usuarios/2/estado", "/admin/usuarios/2/password",
                     "/estudiantes/1/password", "/estudiantes/mi-perfil"):
            with self.subTest(ruta=ruta):
                self.assertEqual(self.cliente.post(ruta, data={}).status_code, 400)


@unittest.skipUnless(CON_BD, MOTIVO_SIN_BD)
class PruebasConBD(BaseConBD):
    """Usan MySQL real (base *_test)."""

    # ================= RF-02 / RNF-01: acceso =================
    def test_login_con_numero_de_control_usuario_y_correo(self):
        correo, _ = self.crear_estudiante("est_login", "99991001")
        self.crear_usuario("coord_login", "coordinador", nombre_usuario="prueba.coord1")
        for ident in ("99991001", correo, "prueba.coord1", "PRUEBA.COORD1"):
            with self.subTest(identificador=ident):
                if ident == "prueba.coord1" or ident == "PRUEBA.COORD1":
                    cliente, r = self.login(ident)
                else:
                    cliente, r = self.login(ident)
                self.assertEqual(r.status_code, 302)
                with cliente.session_transaction() as s:
                    self.assertIn("id_usuario", s)

    def test_credenciales_invalidas_dan_el_mismo_mensaje_generico(self):
        correo = self.crear_usuario("generico", "coordinador")
        self.crear_usuario("inactiva", "coordinador", activo=False)
        casos = [("no_existe_xyz", CLAVE), (correo, "otra-clave-1"),
                 (f"{self.PREFIJO}inactiva@prueba.mx", CLAVE)]
        for ident, clave in casos:
            with self.subTest(identificador=ident):
                cliente, r = self.login(ident, clave)
                self.assertEqual(r.status_code, 401)
                self.assertIn(MENSAJE_LOGIN, r.get_data(as_text=True))
                with cliente.session_transaction() as s:
                    self.assertNotIn("id_usuario", s)

    def test_bloqueo_tras_intentos_fallidos_y_acceso_al_vencer(self):
        correo = self.crear_usuario("bloqueo", "coordinador")
        for _ in range(Config.LOGIN_MAX_INTENTOS):
            self.assertEqual(self.login(correo, "mala-clave-1")[1].status_code, 401)
        # Con la cuenta bloqueada ni la contraseña correcta funciona
        self.assertEqual(self.login(correo)[1].status_code, 401)
        self.assertEqual(self.login(correo)[1].status_code, 401)
        fila = self.consulta("SELECT bloqueado_hasta > NOW() AS vigente FROM usuarios WHERE correo=%s", (correo,))
        self.assertTrue(fila["vigente"])
        # Al vencer el bloqueo se puede entrar y el contador se reinicia
        self.ejecutar("UPDATE usuarios SET bloqueado_hasta = NOW() - INTERVAL 1 MINUTE WHERE correo=%s", (correo,))
        self.assertEqual(self.login(correo)[1].status_code, 302)
        fila = self.consulta("SELECT intentos_fallidos, bloqueado_hasta FROM usuarios WHERE correo=%s", (correo,))
        self.assertEqual(fila["intentos_fallidos"], 0)
        self.assertIsNone(fila["bloqueado_hasta"])

    def test_cuenta_desactivada_pierde_la_sesion_abierta(self):
        correo, _ = self.crear_estudiante("sesion_inactiva", "99991002")
        cliente = self.entrar(correo)
        self.assertEqual(cliente.get("/estudiantes/mi-perfil").status_code, 200)
        self.ejecutar("UPDATE usuarios SET activo = FALSE WHERE correo=%s", (correo,))
        r = cliente.get("/estudiantes/mi-perfil")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login", r.headers["Location"])

    def test_cambio_de_rol_surte_efecto_en_la_sesion_abierta(self):
        correo = self.crear_usuario("rol_cambia", "coordinador")
        cliente = self.entrar(correo)
        self.assertEqual(cliente.get("/estudiantes/").status_code, 200)
        id_rol = self.consulta("SELECT id_rol FROM roles WHERE nombre='empresa'")["id_rol"]
        self.ejecutar("UPDATE usuarios SET id_rol=%s WHERE correo=%s", (id_rol, correo))
        self.assertEqual(cliente.get("/estudiantes/").status_code, 403)

    # ================= contraseña temporal y cambio de contraseña =================
    def test_cuenta_con_contrasena_temporal_debe_cambiarla_antes_de_continuar(self):
        correo = self.crear_usuario("temporal", "coordinador", debe_cambiar=True)
        cliente = self.entrar(correo)
        r = cliente.get("/panel")
        self.assertEqual(r.status_code, 302)
        self.assertIn("/cuenta/password", r.headers["Location"])
        self.assertEqual(cliente.get("/cuenta/password").status_code, 200)  # esta sí se permite
        datos = {"actual": CLAVE, "nueva": "NuevaClave987", "confirmar": "NuevaClave987",
                 "csrf_token": self.token(cliente, "/cuenta/password")}
        self.assertEqual(cliente.post("/cuenta/password", data=datos).status_code, 302)
        self.assertEqual(cliente.get("/panel").status_code, 200)
        self.assertEqual(self.login(correo, "NuevaClave987")[1].status_code, 302)
        self.assertEqual(self.login(correo, CLAVE)[1].status_code, 401)

    def test_cambio_de_contrasena_rechaza_datos_invalidos(self):
        correo = self.crear_usuario("cambio_malo", "coordinador")
        cliente = self.entrar(correo)
        token = self.token(cliente, "/cuenta/password")
        casos = [
            {"actual": "incorrecta-1", "nueva": "NuevaClave987", "confirmar": "NuevaClave987"},
            {"actual": CLAVE, "nueva": "NuevaClave987", "confirmar": "Distinta98765"},
            {"actual": CLAVE, "nueva": "corta", "confirmar": "corta"},
            {"actual": CLAVE, "nueva": CLAVE, "confirmar": CLAVE},
        ]
        for datos in casos:
            with self.subTest(datos=datos):
                r = cliente.post("/cuenta/password", data=dict(datos, csrf_token=token))
                self.assertEqual(r.status_code, 400)
        self.assertEqual(self.login(correo, CLAVE)[1].status_code, 302)  # la clave no cambió

    # ================= RF-03: gestión de cuentas =================
    def _crear_cuenta_admin(self, cliente, sufijo, rol, nombre_usuario=""):
        datos = {"nombre": f"Cuenta {sufijo}", "correo": f"{self.PREFIJO}{sufijo}@prueba.mx",
                 "nombre_usuario": nombre_usuario, "rol": rol, "password": "Temporal123",
                 "csrf_token": self.token(cliente, "/admin/usuarios/nuevo")}
        return cliente.post("/admin/usuarios/nuevo", data=datos)

    def test_administrador_crea_cuentas_de_personal_con_contrasena_temporal(self):
        cliente = self.entrar(self.crear_usuario("admin1", "administrador"))
        for rol in ("personal_administrativo", "coordinador", "jefe_carrera", "empresa", "administrador"):
            with self.subTest(rol=rol):
                r = self._crear_cuenta_admin(cliente, f"nueva_{rol}", rol)
                self.assertEqual(r.status_code, 302)
        fila = self.consulta("""SELECT r.nombre AS rol, u.debe_cambiar_password AS temporal
                                FROM usuarios u JOIN roles r USING (id_rol) WHERE u.correo=%s""",
                             (f"{self.PREFIJO}nueva_jefe_carrera@prueba.mx",))
        self.assertEqual((fila["rol"], fila["temporal"]), ("jefe_carrera", 1))
        # La cuenta creada entra con su usuario y se le pide cambiar la contraseña
        c2 = self.entrar(f"{self.PREFIJO}nueva_coordinador@prueba.mx", "Temporal123")
        self.assertIn("/cuenta/password", c2.get("/panel").headers["Location"])

    def test_administrador_no_puede_crear_estudiantes_ni_asesores_por_este_medio(self):
        cliente = self.entrar(self.crear_usuario("admin2", "administrador"))
        for rol in ("estudiante", "asesor", "inventado"):
            with self.subTest(rol=rol):
                self.assertEqual(self._crear_cuenta_admin(cliente, f"x_{rol}", rol).status_code, 400)
                self.assertIsNone(self.consulta("SELECT 1 AS x FROM usuarios WHERE correo=%s",
                                                (f"{self.PREFIJO}x_{rol}@prueba.mx",)))

    def test_nombre_de_usuario_duplicado_o_con_formato_invalido_se_rechaza(self):
        cliente = self.entrar(self.crear_usuario("admin3", "administrador"))
        self.assertEqual(self._crear_cuenta_admin(cliente, "u1", "coordinador", "prueba.unico").status_code, 302)
        self.assertEqual(self._crear_cuenta_admin(cliente, "u2", "coordinador", "prueba.unico").status_code, 400)
        self.assertEqual(self._crear_cuenta_admin(cliente, "u3", "coordinador", "12345678").status_code, 400)
        self.assertEqual(self._crear_cuenta_admin(cliente, "u4", "coordinador", "con espacio").status_code, 400)

    def test_administrador_no_puede_desactivarse_ni_cambiarse_el_rol(self):
        correo = self.crear_usuario("admin4", "administrador")
        cliente = self.entrar(correo)
        id_usuario = self.consulta("SELECT id_usuario FROM usuarios WHERE correo=%s", (correo,))["id_usuario"]
        cliente.post(f"/admin/usuarios/{id_usuario}/estado",
                     data={"csrf_token": self.token(cliente, "/admin/usuarios")})
        self.assertEqual(self.consulta("SELECT activo FROM usuarios WHERE correo=%s", (correo,))["activo"], 1)
        datos = {"nombre": "Nuevo Nombre", "correo": correo, "nombre_usuario": "", "rol": "coordinador",
                 "csrf_token": self.token(cliente, f"/admin/usuarios/{id_usuario}/editar")}
        self.assertEqual(cliente.post(f"/admin/usuarios/{id_usuario}/editar", data=datos).status_code, 302)
        fila = self.consulta("SELECT u.nombre, r.nombre AS rol FROM usuarios u JOIN roles r USING(id_rol) "
                             "WHERE u.correo=%s", (correo,))
        self.assertEqual((fila["nombre"], fila["rol"]), ("Nuevo Nombre", "administrador"))

    def test_administrador_desactiva_y_restablece_contrasena_de_otra_cuenta(self):
        cliente = self.entrar(self.crear_usuario("admin5", "administrador"))
        correo = self.crear_usuario("objetivo", "coordinador")
        id_obj = self.consulta("SELECT id_usuario FROM usuarios WHERE correo=%s", (correo,))["id_usuario"]
        cliente.post(f"/admin/usuarios/{id_obj}/estado", data={"csrf_token": self.token(cliente, "/admin/usuarios")})
        self.assertEqual(self.login(correo)[1].status_code, 401)  # desactivada
        cliente.post(f"/admin/usuarios/{id_obj}/estado", data={"csrf_token": self.token(cliente, "/admin/usuarios")})
        r = cliente.post(f"/admin/usuarios/{id_obj}/password",
                         data={"password": "Provisional77", "csrf_token": self.token(cliente, f"/admin/usuarios/{id_obj}/password")})
        self.assertEqual(r.status_code, 302)
        c2 = self.entrar(correo, "Provisional77")
        self.assertIn("/cuenta/password", c2.get("/panel").headers["Location"])

    def test_administrador_no_ve_ni_edita_datos_academicos_de_estudiantes(self):
        _, id_est = self.crear_estudiante("est_oculto", "99991003")
        cliente = self.entrar(self.crear_usuario("admin6", "administrador"))
        for ruta in ("/estudiantes/", f"/estudiantes/{id_est}", f"/estudiantes/{id_est}/editar"):
            self.assertEqual(cliente.get(ruta).status_code, 403, ruta)
        # y tampoco puede editar la cuenta de un estudiante desde la gestión de usuarios
        id_usr = self.consulta("SELECT id_usuario FROM estudiantes WHERE id_estudiante=%s", (id_est,))["id_usuario"]
        self.assertEqual(cliente.get(f"/admin/usuarios/{id_usr}/editar").status_code, 403)

    # ================= RF-01: datos del estudiante =================
    def _alta_estudiante(self, cliente, num_control, **extra):
        datos = {"nombre": "Alumno Prueba", "correo": f"{self.PREFIJO}al_{num_control}@prueba.mx",
                 "num_control": num_control, "carrera": "Sistemas", "semestre": "9", "telefono": "",
                 "total_creditos": "", "asesor_interno": "", "asesor_externo": "",
                 "password": "Temporal123",
                 "csrf_token": self.token(cliente, "/estudiantes/nuevo")}
        datos.update(extra)
        return cliente.post("/estudiantes/nuevo", data=datos)

    def test_personal_registra_estudiante_con_creditos_y_asesores(self):
        cliente = self.entrar(self.crear_usuario("pers1", "personal_administrativo"))
        r = self._alta_estudiante(cliente, "99992001", total_creditos="215",
                                  asesor_interno="Dra. Interna Prueba", asesor_externo="Ing. Externo Prueba")
        self.assertEqual(r.status_code, 302)
        fila = self.consulta("SELECT * FROM estudiantes WHERE num_control='99992001'")
        self.assertEqual((fila["total_creditos"], fila["asesor_interno"], fila["asesor_externo"]),
                         (215, "Dra. Interna Prueba", "Ing. Externo Prueba"))
        ficha = cliente.get(f"/estudiantes/{fila['id_estudiante']}").get_data(as_text=True)
        for texto in ("99992001", "215", "Dra. Interna Prueba", "Ing. Externo Prueba"):
            self.assertIn(texto, ficha)

    def test_creditos_y_asesores_son_opcionales_pero_validados(self):
        cliente = self.entrar(self.crear_usuario("pers2", "personal_administrativo"))
        self.assertEqual(self._alta_estudiante(cliente, "99992002").status_code, 302)
        fila = self.consulta("SELECT total_creditos, asesor_interno FROM estudiantes WHERE num_control='99992002'")
        self.assertIsNone(fila["total_creditos"])
        self.assertIsNone(fila["asesor_interno"])
        for malo in ("-5", "abc", "1000", "12.5"):
            with self.subTest(creditos=malo):
                self.assertEqual(self._alta_estudiante(cliente, "99992003", total_creditos=malo).status_code, 400)
        self.assertEqual(self._alta_estudiante(cliente, "99992003", asesor_interno="x" * 121).status_code, 400)

    def test_personal_edita_creditos_y_asesores(self):
        cliente = self.entrar(self.crear_usuario("pers3", "personal_administrativo"))
        _, id_est = self.crear_estudiante("est_edit", "99992004")
        ficha = self.consulta("SELECT u.nombre, u.correo FROM estudiantes e JOIN usuarios u USING(id_usuario) "
                              "WHERE e.id_estudiante=%s", (id_est,))
        datos = {"nombre": ficha["nombre"], "correo": ficha["correo"], "num_control": "99992004",
                 "carrera": "Sistemas", "semestre": "9", "telefono": "4271234567", "total_creditos": "180",
                 "asesor_interno": "Asesor A", "asesor_externo": "",
                 "csrf_token": self.token(cliente, f"/estudiantes/{id_est}/editar")}
        self.assertEqual(cliente.post(f"/estudiantes/{id_est}/editar", data=datos).status_code, 302)
        fila = self.consulta("SELECT total_creditos, asesor_interno, asesor_externo FROM estudiantes "
                             "WHERE id_estudiante=%s", (id_est,))
        self.assertEqual((fila["total_creditos"], fila["asesor_interno"], fila["asesor_externo"]),
                         (180, "Asesor A", None))

    def test_estudiante_nuevo_entra_con_su_numero_de_control_y_cambia_la_contrasena_temporal(self):
        cliente = self.entrar(self.crear_usuario("pers4", "personal_administrativo"))
        self.assertEqual(self._alta_estudiante(cliente, "99992005").status_code, 302)
        est = self.entrar("99992005", "Temporal123")
        self.assertIn("/cuenta/password", est.get("/estudiantes/mi-perfil").headers["Location"])

    # ================= RF-04 / RNF-02 / RNF-04: acceso por registro propio =================
    def test_estudiante_solo_puede_ver_su_propia_ficha(self):
        correo_a, id_a = self.crear_estudiante("est_a", "99993001")
        _, id_b = self.crear_estudiante("est_b", "99993002")
        cliente = self.entrar(correo_a)
        self.assertEqual(cliente.get(f"/estudiantes/{id_a}").status_code, 200)
        self.assertEqual(cliente.get(f"/estudiantes/{id_b}").status_code, 403)  # acceso cruzado denegado
        self.assertEqual(cliente.get("/estudiantes/mi-perfil").status_code, 200)
        self.assertNotIn("99993002", cliente.get("/estudiantes/mi-perfil").get_data(as_text=True))

    def test_estudiante_solo_modifica_su_telefono(self):
        correo, id_est = self.crear_estudiante("est_tel", "99993003")
        cliente = self.entrar(correo)
        datos = {"telefono": "4271112233", "total_creditos": "999", "asesor_interno": "Intento",
                 "carrera": "Otra", "csrf_token": self.token(cliente, "/estudiantes/mi-perfil")}
        self.assertEqual(cliente.post("/estudiantes/mi-perfil", data=datos).status_code, 302)
        fila = self.consulta("SELECT * FROM estudiantes WHERE id_estudiante=%s", (id_est,))
        self.assertEqual(fila["telefono"], "4271112233")
        self.assertIsNone(fila["total_creditos"])
        self.assertIsNone(fila["asesor_interno"])
        self.assertEqual(fila["carrera"], "Sistemas")
        datos["telefono"] = "no-es-telefono!"
        self.assertEqual(cliente.post("/estudiantes/mi-perfil", data=datos).status_code, 400)

    def test_coordinador_y_jefe_de_carrera_consultan_solo_en_lectura(self):
        _, id_est = self.crear_estudiante("est_lectura", "99993004")
        for sufijo, rol in (("coord_r", "coordinador"), ("jefe_r", "jefe_carrera")):
            with self.subTest(rol=rol):
                cliente = self.entrar(self.crear_usuario(sufijo, rol))
                self.assertEqual(cliente.get("/estudiantes/").status_code, 200)
                self.assertEqual(cliente.get(f"/estudiantes/{id_est}").status_code, 200)
                for ruta in ("/estudiantes/nuevo", f"/estudiantes/{id_est}/editar",
                             f"/estudiantes/{id_est}/password"):
                    self.assertEqual(cliente.get(ruta).status_code, 403, ruta)
                datos = {"csrf_token": self.token(cliente, "/estudiantes/")}
                self.assertEqual(cliente.post(f"/estudiantes/{id_est}/estado", data=datos).status_code, 403)

    def test_personal_restablece_la_contrasena_de_un_estudiante_y_levanta_el_bloqueo(self):
        correo, id_est = self.crear_estudiante("est_reset", "99993005")
        for _ in range(Config.LOGIN_MAX_INTENTOS):
            self.login("99993005", "mala-clave-1")
        self.assertEqual(self.login("99993005")[1].status_code, 401)  # bloqueada
        personal = self.entrar(self.crear_usuario("pers5", "personal_administrativo"))
        ruta = f"/estudiantes/{id_est}/password"
        r = personal.post(ruta, data={"password": "Provisional77", "csrf_token": self.token(personal, ruta)})
        self.assertEqual(r.status_code, 302)
        est = self.entrar("99993005", "Provisional77")
        self.assertIn("/cuenta/password", est.get("/panel").headers["Location"])
        self.assertEqual(personal.post(ruta, data={"password": "corta", "csrf_token": self.token(personal, ruta)}).status_code, 400)

    # ================= Excepción autorizada y migración =================
    def test_personal_administrativo_conserva_acceso_a_empresas_y_proyectos(self):
        cliente = self.entrar(self.crear_usuario("pers6", "personal_administrativo"))
        self.assertEqual(cliente.get("/empresas/").status_code, 200)
        self.assertEqual(cliente.get("/proyectos/").status_code, 200)

    def test_migracion_agrega_roles_nuevos_y_conserva_asesor(self):
        nombres = {f["nombre"] for f in [self.consulta("SELECT nombre FROM roles WHERE nombre=%s", (n,))
                                         for n in ("personal_administrativo", "jefe_carrera", "asesor")] if f}
        self.assertEqual(nombres, {"personal_administrativo", "jefe_carrera", "asesor"})

    # ================= Bitácora =================
    def test_la_bitacora_registra_eventos_sin_contrasenas_ni_identificadores_escritos(self):
        correo = self.crear_usuario("bitacora", "coordinador")
        self.login("identificador_desconocido_qwerty", "SecretoRaro123xyz")
        self.login(correo, "OtroSecretoRaro456")
        self.entrar(correo)
        texto = (Path(Config.LOG_DIR) / "sigser.log").read_text(encoding="utf-8")
        for esperado in ("login_ok", "login_fallido", "motivo=desconocido", "motivo=credenciales"):
            self.assertIn(esperado, texto)
        for prohibido in ("SecretoRaro123xyz", "OtroSecretoRaro456", "identificador_desconocido_qwerty", CLAVE):
            self.assertNotIn(prohibido, texto)


if __name__ == "__main__":
    unittest.main()
