import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from app.servicios.permisos import roles_required
from app.datos.db import execute, query_all, query_one
from app.servicios.validacion import CORREO_RE, RFC_RE, TELEFONO_RE, limpio

bp = Blueprint("empresas", __name__, url_prefix="/empresas")
GESTION = ("coordinador", "administrador", "personal_administrativo")
CAMPOS = ("razon_social", "rfc", "giro", "responsable", "correo_contacto", "telefono", "direccion")


def _validar(d):
    e = []
    if not d["razon_social"] or len(d["razon_social"]) > 150:
        e.append("La razón social es obligatoria (máx. 150 caracteres).")
    if d["rfc"] and not RFC_RE.match(d["rfc"]):
        e.append("El RFC no tiene un formato válido (12 o 13 caracteres).")
    if len(d["giro"]) > 100 or len(d["responsable"]) > 120 or len(d["direccion"]) > 200:
        e.append("Alguno de los campos excede la longitud permitida.")
    if d["correo_contacto"] and not CORREO_RE.match(d["correo_contacto"]):
        e.append("El correo de contacto no es válido.")
    if d["telefono"] and not TELEFONO_RE.match(d["telefono"]):
        e.append("El teléfono no es válido.")
    return e


def _leer_form():
    d = {c: limpio(request.form, c) for c in CAMPOS}
    d["rfc"] = d["rfc"].upper()
    return d


def _valores(d):
    return tuple(d[c] or None for c in CAMPOS)


@bp.route("/")
@roles_required(*GESTION)
def lista():
    q = request.args.get("q", "").strip()
    sql = "SELECT * FROM empresas"
    params = ()
    if q:
        sql += " WHERE razon_social LIKE %s OR rfc LIKE %s OR responsable LIKE %s"
        params = (f"%{q}%",) * 3
    return render_template("empresas_lista.html", filas=query_all(sql + " ORDER BY razon_social", params), q=q)


@bp.route("/nueva", methods=["GET", "POST"])
@roles_required(*GESTION)
def nueva():
    datos = {c: "" for c in CAMPOS}
    if request.method == "POST":
        datos = _leer_form()
        errores = _validar(datos)
        if not errores:
            try:
                execute(f"""INSERT INTO empresas ({", ".join(CAMPOS)})
                            VALUES (%s,%s,%s,%s,%s,%s,%s)""", _valores(datos))
                flash("Empresa registrada.", "success")
                return redirect(url_for("empresas.lista"))
            except mysql.connector.Error:
                errores.append("No se pudo guardar la empresa.")
        for m in errores:
            flash(m, "danger")
        return render_template("empresas_form.html", datos=datos, nueva=True), 400
    return render_template("empresas_form.html", datos=datos, nueva=True)


@bp.route("/<int:id_empresa>/editar", methods=["GET", "POST"])
@roles_required(*GESTION)
def editar(id_empresa):
    actual = query_one("SELECT * FROM empresas WHERE id_empresa=%s", (id_empresa,))
    if not actual:
        abort(404)
    if request.method == "POST":
        datos = _leer_form()
        errores = _validar(datos)
        if not errores:
            try:
                execute("""UPDATE empresas SET razon_social=%s, rfc=%s, giro=%s, responsable=%s,
                           correo_contacto=%s, telefono=%s, direccion=%s WHERE id_empresa=%s""",
                        _valores(datos) + (id_empresa,))
                flash("Empresa actualizada.", "success")
                return redirect(url_for("empresas.lista"))
            except mysql.connector.Error:
                errores.append("No se pudo actualizar la empresa.")
        for m in errores:
            flash(m, "danger")
        return render_template("empresas_form.html", datos=datos, nueva=False, id_empresa=id_empresa), 400
    datos = {c: actual[c] or "" for c in CAMPOS}
    return render_template("empresas_form.html", datos=datos, nueva=False, id_empresa=id_empresa)

# Portal de autoservicio para cuentas empresariales.
@bp.route('/mi-perfil', methods=['GET', 'POST'])
@roles_required('empresa')
def mi_perfil():
    from flask import session
    actual = query_one('SELECT * FROM empresas WHERE id_usuario=%s', (session['id_usuario'],))
    datos = {c: (actual[c] or '') for c in CAMPOS} if actual else {c: '' for c in CAMPOS}
    if request.method == 'POST':
        datos = _leer_form()
        errores = _validar(datos)
        if not errores:
            try:
                if actual:
                    execute('''UPDATE empresas SET razon_social=%s, rfc=%s, giro=%s, responsable=%s,
                               correo_contacto=%s, telefono=%s, direccion=%s WHERE id_usuario=%s''',
                            _valores(datos) + (session['id_usuario'],))
                else:
                    execute('''INSERT INTO empresas (id_usuario, razon_social, rfc, giro, responsable,
                               correo_contacto, telefono, direccion) VALUES (%s,%s,%s,%s,%s,%s,%s,%s)''',
                            (session['id_usuario'],) + _valores(datos))
                flash('Perfil empresarial guardado.', 'success')
                return redirect(url_for('proyectos.mis_proyectos'))
            except mysql.connector.Error:
                errores.append('No se pudo guardar el perfil. Verifica que el RFC no esté duplicado.')
        for m in errores:
            flash(m, 'danger')
        return render_template('empresas_portal_perfil.html', datos=datos), 400
    return render_template('empresas_portal_perfil.html', datos=datos)

# Consulta de candidatos: la empresa solo ve postulaciones de sus propios proyectos.
@bp.route('/mis-postulaciones')
@roles_required('empresa')
def mis_postulaciones():
    from flask import session
    empresa = query_one('SELECT id_empresa, razon_social FROM empresas WHERE id_usuario=%s',
                        (session['id_usuario'],))
    if not empresa:
        flash('Completa primero el perfil de tu empresa.', 'warning')
        return redirect(url_for('empresas.mi_perfil'))
    estado = request.args.get('estado', '')
    estados = ('enviada', 'en_revision', 'aprobada', 'rechazada', 'cancelada')
    sql = '''SELECT s.id_solicitud, s.estado, s.fecha_solicitud,
                    p.id_proyecto, p.titulo, p.tipo,
                    u.nombre AS estudiante, e.num_control, e.carrera, e.semestre
             FROM solicitudes s
             JOIN proyectos p ON p.id_proyecto=s.id_proyecto
             JOIN estudiantes e ON e.id_estudiante=s.id_estudiante
             JOIN usuarios u ON u.id_usuario=e.id_usuario
             WHERE p.id_empresa=%s'''
    params = [empresa['id_empresa']]
    if estado in estados:
        sql += ' AND s.estado=%s'
        params.append(estado)
    sql += ' ORDER BY s.fecha_solicitud DESC'
    filas = query_all(sql, tuple(params))
    return render_template('empresas_postulaciones.html', empresa=empresa, filas=filas,
                           estado=estado if estado in estados else '', estados=estados)
