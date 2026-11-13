import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.servicios.permisos import roles_required
from app.datos.db import execute, get_db, query_all, query_one
from app.servicios.seguridad import hash_password
from app.servicios.validacion import CORREO_RE, TELEFONO_RE, limpio

bp = Blueprint("estudiantes", __name__, url_prefix="/estudiantes")
GESTION = ("coordinador", "administrador")
CAMPOS = ("nombre", "correo", "num_control", "carrera", "semestre", "telefono")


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
    if creando and len(d.get("password", "")) < 8:
        e.append("La contraseña temporal debe tener al menos 8 caracteres.")
    if query_one("SELECT 1 FROM usuarios WHERE correo=%s AND id_usuario<>%s",
                 (d["correo"], id_usuario)):
        e.append("Ya existe un usuario con ese correo.")
    if query_one("SELECT 1 FROM estudiantes WHERE num_control=%s AND id_estudiante<>%s",
                 (d["num_control"], id_estudiante)):
        e.append("Ya existe un estudiante con ese número de control.")
    return e


def _leer_form():
    d = {c: limpio(request.form, c) for c in CAMPOS}
    d["correo"] = d["correo"].lower()
    return d


@bp.route("/")
@roles_required(*GESTION)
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
    return render_template("estudiantes_lista.html", filas=query_all(sql, params), q=q)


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
                cur.execute(
                    "INSERT INTO usuarios (id_rol, correo, password_hash, nombre) VALUES (%s,%s,%s,%s)",
                    (id_rol, datos["correo"], hash_password(datos["password"]), datos["nombre"]))
                cur.execute(
                    """INSERT INTO estudiantes (id_usuario, num_control, carrera, semestre, telefono)
                       VALUES (%s,%s,%s,%s,%s)""",
                    (cur.lastrowid, datos["num_control"], datos["carrera"],
                     int(datos["semestre"]), datos["telefono"] or None))
                db.commit()
                flash("Estudiante registrado.", "success")
                return redirect(url_for("estudiantes.lista"))
            except mysql.connector.Error:
                db.rollback()
                errores.append("No se pudo guardar el estudiante. Intenta de nuevo.")
            finally:
                cur.close()
        for m in errores:
            flash(m, "danger")
        return render_template("estudiantes_form.html", datos=datos, creando=True), 400
    return render_template("estudiantes_form.html", datos=datos, creando=True)


@bp.route("/<int:id_estudiante>/editar", methods=["GET", "POST"])
@roles_required(*GESTION)
def editar(id_estudiante):
    actual = query_one(
        """SELECT e.id_estudiante, e.id_usuario, e.num_control, e.carrera, e.semestre,
                  e.telefono, u.nombre, u.correo
           FROM estudiantes e JOIN usuarios u ON u.id_usuario = e.id_usuario
           WHERE e.id_estudiante = %s""", (id_estudiante,))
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
                    """UPDATE estudiantes SET num_control=%s, carrera=%s, semestre=%s, telefono=%s
                       WHERE id_estudiante=%s""",
                    (datos["num_control"], datos["carrera"], int(datos["semestre"]),
                     datos["telefono"] or None, id_estudiante))
                db.commit()
                flash("Estudiante actualizado.", "success")
                return redirect(url_for("estudiantes.lista"))
            except mysql.connector.Error:
                db.rollback()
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
    flash("Estado de la cuenta actualizado.", "success")
    return redirect(url_for("estudiantes.lista"))
