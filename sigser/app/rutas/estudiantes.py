"""Estudiantes (RF-01, RF-03, RF-04): alta y edición por personal administrativo,
consulta de solo lectura para coordinador y jefe de carrera, y perfil propio del estudiante."""
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.datos import estudiantes as datos_est
from app.datos import usuarios as datos_usr
from app.datos.db import execute, get_db, query_all, query_one
from app.servicios.permisos import (COORDINADOR, ESTUDIANTE, JEFE_CARRERA, PERSONAL_ADMIN,
                                    roles_required)
from app.servicios.registro import registrar_error, registrar_evento
from app.servicios.seguridad import hash_password
from app.servicios.validacion import CORREO_RE, TELEFONO_RE, errores_password, limpio

bp = Blueprint("estudiantes", __name__, url_prefix="/estudiantes")

GESTION = (PERSONAL_ADMIN,)                      # alta, edición, activar y restablecer contraseña
CONSULTA = (PERSONAL_ADMIN, COORDINADOR, JEFE_CARRERA)  # lectura (aún sin límite por carrera)
CAMPOS = ("nombre", "correo", "num_control", "carrera", "semestre", "telefono",
          "total_creditos", "asesor_interno", "asesor_externo", "nss", "seguro_facultativo_vigente")
CREDITOS_MAX = 999  # límite provisional; ajustar al plan de estudios cuando se confirme


def _validar(d, creando, id_estudiante=0, id_usuario=0):
    e = []
    if not d["nombre"] or len(d["nombre"]) > 120:
        e.append("El nombre es obligatorio (máx. 120 caracteres).")
    if not CORREO_RE.match(d["correo"]) or len(d["correo"]) > 120:
        e.append("El correo no es válido.")
    if not (d["num_control"].isdigit() and len(d["num_control"]) == 8):
        e.append("El número de control debe tener exactamente 8 dígitos.")
    if not d["carrera"] or len(d["carrera"]) > 80:
        e.append("La carrera es obligatoria (máx. 80 caracteres).")
    if not (d["semestre"].isdigit() and 1 <= int(d["semestre"]) <= 15):
        e.append("El semestre debe ser un número entre 1 y 15.")
    if d["telefono"] and not TELEFONO_RE.match(d["telefono"]):
        e.append("El teléfono no es válido.")
    if d["total_creditos"] and not (d["total_creditos"].isdigit()
                                    and int(d["total_creditos"]) <= CREDITOS_MAX):
        e.append(f"El total de créditos debe ser un número entre 0 y {CREDITOS_MAX}.")
    if len(d["nss"]) > 20:
        e.append("El NSS no puede pasar de 20 caracteres.")
    for campo, etiqueta in (("asesor_interno", "asesor interno"), ("asesor_externo", "asesor externo")):
        if len(d[campo]) > 120:
            e.append(f"El nombre del {etiqueta} no puede pasar de 120 caracteres.")
    if creando:
        e.extend(errores_password(d.get("password", "")))
    if datos_usr.correo_duplicado(d["correo"], id_usuario):
        e.append("Ya existe un usuario con ese correo.")
    if query_one("SELECT 1 FROM estudiantes WHERE num_control=%s AND id_estudiante<>%s",
                 (d["num_control"], id_estudiante)):
        e.append("Ya existe un estudiante con ese número de control.")
    return e


def _leer_form():
    d = {c: limpio(request.form, c) for c in CAMPOS}
    d["correo"] = d["correo"].lower()
    d["seguro_facultativo_vigente"] = "1" if request.form.get("seguro_facultativo_vigente") == "1" else "0"
    return d


def _creditos(d):
    return int(d["total_creditos"]) if d["total_creditos"] else None


@bp.route("/")
@roles_required(*CONSULTA)
def lista():
    q = request.args.get("q", "").strip()
    sql = """SELECT e.id_estudiante, e.num_control, u.nombre, u.correo,
                    e.carrera, e.semestre, u.activo
             FROM estudiantes e JOIN usuarios u ON u.id_usuario = e.id_usuario"""
    params = ()
    if q:
        sql += " WHERE u.nombre LIKE %s OR e.num_control LIKE %s OR u.correo LIKE %s"
        params = (f"%{q}%",) * 3
    sql += " ORDER BY u.nombre"
    return render_template("estudiantes_lista.html", filas=query_all(sql, params), q=q,
                           puede_gestionar=session["rol"] in GESTION)


@bp.route("/<int:id_estudiante>")
@roles_required(*CONSULTA, ESTUDIANTE)
def ver(id_estudiante):
    """Ficha de solo lectura. El estudiante solo puede abrir la suya (control por registro)."""
    if session["rol"] == ESTUDIANTE and \
            datos_est.id_estudiante_de_usuario(session["id_usuario"]) != id_estudiante:
        registrar_evento("acceso_denegado", recurso=f"estudiante:{id_estudiante}")
        abort(403)
    ficha = datos_est.obtener_ficha(id_estudiante)
    if not ficha:
        abort(404)
    return render_template("estudiante_ficha.html", f=ficha, propio=False,
                           puede_gestionar=session["rol"] in GESTION)


@bp.route("/mi-perfil", methods=["GET", "POST"])
@roles_required(ESTUDIANTE)
def mi_perfil():
    """El estudiante consulta su ficha y solo puede actualizar su teléfono."""
    ficha = datos_est.obtener_ficha_de_usuario(session["id_usuario"])
    if not ficha:
        abort(404)
    if request.method == "POST":
        telefono = limpio(request.form, "telefono")
        if telefono and not TELEFONO_RE.match(telefono):
            flash("El teléfono no es válido.", "danger")
            return render_template("estudiante_ficha.html", f=ficha, propio=True,
                                   telefono=telefono), 400
        datos_est.actualizar_telefono(session["id_usuario"], telefono or None)
        registrar_evento("perfil_telefono_actualizado")
        flash("Teléfono actualizado.", "success")
        return redirect(url_for("estudiantes.mi_perfil"))
    return render_template("estudiante_ficha.html", f=ficha, propio=True)


@bp.route("/nuevo", methods=["GET", "POST"])
@roles_required(*GESTION)
def nuevo():
    datos = {c: "" for c in CAMPOS}
    if request.method == "POST":
        datos = _leer_form()
        datos["password"] = request.form.get("password", "")
        errores = _validar(datos, creando=True)
        if not errores:
            db = get_db()
            cur = db.cursor()
            try:
                cur.execute("SELECT id_rol FROM roles WHERE nombre='estudiante'")
                id_rol = cur.fetchone()[0]
                # Cuenta con contraseña temporal: el estudiante debe cambiarla al entrar
                cur.execute(
                    """INSERT INTO usuarios (id_rol, correo, password_hash, nombre, debe_cambiar_password)
                       VALUES (%s,%s,%s,%s,TRUE)""",
                    (id_rol, datos["correo"], hash_password(datos["password"]), datos["nombre"]))
                cur.execute(
                    """INSERT INTO estudiantes (id_usuario, num_control, carrera, semestre, telefono,
                                                total_creditos, asesor_interno, asesor_externo, nss,
                                                seguro_facultativo_vigente)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (cur.lastrowid, datos["num_control"], datos["carrera"], int(datos["semestre"]),
                     datos["telefono"] or None, _creditos(datos),
                     datos["asesor_interno"] or None, datos["asesor_externo"] or None,
                     datos["nss"] or None, datos["seguro_facultativo_vigente"] == "1"))
                db.commit()
                registrar_evento("estudiante_creado", num_control=datos["num_control"])
                flash("Estudiante registrado. Deberá cambiar la contraseña temporal al entrar.", "success")
                return redirect(url_for("estudiantes.lista"))
            except mysql.connector.Error as e:
                db.rollback()
                registrar_error("estudiante_crear", e)
                errores.append("No se pudo guardar el estudiante. Intenta de nuevo.")
            finally:
                cur.close()
        for m in errores:
            flash(m, "danger")
        datos.pop("password", None)
        return render_template("estudiantes_form.html", datos=datos, creando=True), 400
    return render_template("estudiantes_form.html", datos=datos, creando=True)


@bp.route("/<int:id_estudiante>/editar", methods=["GET", "POST"])
@roles_required(*GESTION)
def editar(id_estudiante):
    actual = datos_est.obtener_ficha(id_estudiante)
    if not actual:
        abort(404)
    if request.method == "POST":
        datos = _leer_form()
        errores = _validar(datos, False, id_estudiante, actual["id_usuario"])
        if not errores:
            db = get_db()
            cur = db.cursor()
            try:
                cur.execute("UPDATE usuarios SET nombre=%s, correo=%s WHERE id_usuario=%s",
                            (datos["nombre"], datos["correo"], actual["id_usuario"]))
                cur.execute(
                    """UPDATE estudiantes SET num_control=%s, carrera=%s, semestre=%s, telefono=%s,
                              total_creditos=%s, asesor_interno=%s, asesor_externo=%s,
                              nss=%s, seguro_facultativo_vigente=%s
                       WHERE id_estudiante=%s""",
                    (datos["num_control"], datos["carrera"], int(datos["semestre"]),
                     datos["telefono"] or None, _creditos(datos),
                     datos["asesor_interno"] or None, datos["asesor_externo"] or None,
                     datos["nss"] or None, datos["seguro_facultativo_vigente"] == "1",
                     id_estudiante))
                db.commit()
                registrar_evento("estudiante_editado", id_estudiante=id_estudiante)
                flash("Estudiante actualizado.", "success")
                return redirect(url_for("estudiantes.lista"))
            except mysql.connector.Error as e:
                db.rollback()
                registrar_error("estudiante_editar", e)
                errores.append("No se pudo actualizar el estudiante.")
            finally:
                cur.close()
        for m in errores:
            flash(m, "danger")
        return render_template("estudiantes_form.html", datos=datos, creando=False,
                               id_estudiante=id_estudiante), 400
    datos = {c: str(actual[c] if actual[c] is not None else "") for c in CAMPOS}
    return render_template("estudiantes_form.html", datos=datos, creando=False,
                           id_estudiante=id_estudiante)


@bp.route("/<int:id_estudiante>/estado", methods=["POST"])
@roles_required(*GESTION)
def estado(id_estudiante):
    """Activa/desactiva la cuenta (no se borra: hay historial ligado)."""
    execute("""UPDATE usuarios SET activo = NOT activo
               WHERE id_usuario = (SELECT id_usuario FROM estudiantes WHERE id_estudiante = %s)""",
            (id_estudiante,))
    registrar_evento("estudiante_estado_cambiado", id_estudiante=id_estudiante)
    flash("Estado de la cuenta actualizado.", "success")
    return redirect(url_for("estudiantes.lista"))


@bp.route("/<int:id_estudiante>/password", methods=["GET", "POST"])
@roles_required(*GESTION)
def restablecer_password(id_estudiante):
    """Contraseña temporal para el estudiante (también levanta un bloqueo por intentos)."""
    ficha = datos_est.obtener_ficha(id_estudiante)
    if not ficha:
        abort(404)
    cuenta = {"nombre": ficha["nombre"], "correo": ficha["correo"]}
    cancelar = url_for("estudiantes.lista")
    if request.method == "POST":
        errores = errores_password(request.form.get("password", ""))
        if not errores:
            datos_usr.fijar_password(ficha["id_usuario"], hash_password(request.form["password"]),
                                     debe_cambiar=True)
            registrar_evento("password_restablecida", id_estudiante=id_estudiante)
            flash("Contraseña temporal asignada. Deberá cambiarla al entrar.", "success")
            return redirect(cancelar)
        for m in errores:
            flash(m, "danger")
        return render_template("restablecer_password.html", cuenta=cuenta, cancelar=cancelar), 400
    return render_template("restablecer_password.html", cuenta=cuenta, cancelar=cancelar)
