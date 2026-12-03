import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.servicios.permisos import login_required, roles_required
from app.datos.db import execute, query_all, query_one
from app.servicios.validacion import limpio

bp = Blueprint("proyectos", __name__, url_prefix="/proyectos")
GESTION = ("coordinador", "administrador", "personal_administrativo")
CAMPOS = ("id_empresa", "tipo", "titulo", "descripcion", "cupo", "horas_requeridas")
TIPOS = {"servicio_social": "Servicio social", "residencia": "Residencia profesional"}


def _validar(d):
    e = []
    if not (d["id_empresa"].isdigit() and
            query_one("SELECT 1 FROM empresas WHERE id_empresa=%s", (int(d["id_empresa"]),))):
        e.append("Selecciona una empresa válida.")
    if d["tipo"] not in TIPOS:
        e.append("Selecciona un tipo de proyecto válido.")
    if not d["titulo"] or len(d["titulo"]) > 150:
        e.append("El título es obligatorio (máx. 150 caracteres).")
    if not (d["cupo"].isdigit() and 1 <= int(d["cupo"]) <= 100):
        e.append("El cupo debe ser un número entre 1 y 100.")
    if d["tipo"] in ("servicio_social", "residencia"):
        d["horas_requeridas"] = "500" if d["tipo"] == "servicio_social" else "600"
    return e


def _leer_form():
    return {c: limpio(request.form, c) for c in CAMPOS}


def _empresas():
    return query_all("SELECT id_empresa, razon_social FROM empresas ORDER BY razon_social")


@bp.route("/")
@login_required
def lista():
    gestion = session.get("rol") in GESTION
    tipo = request.args.get("tipo", "")
    sql = """SELECT p.*, e.razon_social FROM proyectos p
             JOIN empresas e ON e.id_empresa = p.id_empresa WHERE 1=1"""
    params = []
    if not gestion:
        sql += " AND p.estado = 'abierto'"   # los demás roles solo ven proyectos abiertos
    if tipo in TIPOS:
        sql += " AND p.tipo = %s"
        params.append(tipo)
    sql += " ORDER BY p.estado, p.titulo"
    return render_template("proyectos_lista.html", filas=query_all(sql, tuple(params)),
                           gestion=gestion, tipo=tipo, tipos=TIPOS)


@bp.route("/nuevo", methods=["GET", "POST"])
@roles_required(*GESTION)
def nuevo():
    datos = {c: "" for c in CAMPOS}
    datos.update(cupo="1", horas_requeridas="500")
    if request.method == "POST":
        datos = _leer_form()
        errores = _validar(datos)
        if not errores:
            try:
                execute("""INSERT INTO proyectos
                           (id_empresa, tipo, titulo, descripcion, cupo, horas_requeridas)
                           VALUES (%s,%s,%s,%s,%s,%s)""",
                        (int(datos["id_empresa"]), datos["tipo"], datos["titulo"],
                         datos["descripcion"] or None, int(datos["cupo"]),
                         int(datos["horas_requeridas"])))
                flash("Proyecto registrado.", "success")
                return redirect(url_for("proyectos.lista"))
            except mysql.connector.Error:
                errores.append("No se pudo guardar el proyecto.")
        for m in errores:
            flash(m, "danger")
        return render_template("proyectos_form.html", datos=datos, empresas=_empresas(),
                               tipos=TIPOS, nuevo=True), 400
    return render_template("proyectos_form.html", datos=datos, empresas=_empresas(),
                           tipos=TIPOS, nuevo=True)


@bp.route("/<int:id_proyecto>/editar", methods=["GET", "POST"])
@roles_required(*GESTION)
def editar(id_proyecto):
    actual = query_one("SELECT * FROM proyectos WHERE id_proyecto=%s", (id_proyecto,))
    if not actual:
        abort(404)
    if request.method == "POST":
        datos = _leer_form()
        errores = _validar(datos)
        if not errores:
            try:
                execute("""UPDATE proyectos SET id_empresa=%s, tipo=%s, titulo=%s, descripcion=%s,
                           cupo=%s, horas_requeridas=%s WHERE id_proyecto=%s""",
                        (int(datos["id_empresa"]), datos["tipo"], datos["titulo"],
                         datos["descripcion"] or None, int(datos["cupo"]),
                         int(datos["horas_requeridas"]), id_proyecto))
                flash("Proyecto actualizado.", "success")
                return redirect(url_for("proyectos.lista"))
            except mysql.connector.Error:
                errores.append("No se pudo actualizar el proyecto.")
        for m in errores:
            flash(m, "danger")
        return render_template("proyectos_form.html", datos=datos, empresas=_empresas(),
                               tipos=TIPOS, nuevo=False, id_proyecto=id_proyecto), 400
    datos = {c: str(actual[c] if actual[c] is not None else "") for c in CAMPOS}
    return render_template("proyectos_form.html", datos=datos, empresas=_empresas(),
                           tipos=TIPOS, nuevo=False, id_proyecto=id_proyecto)


@bp.route("/<int:id_proyecto>/estado", methods=["POST"])
@roles_required(*GESTION)
def estado(id_proyecto):
    execute("""UPDATE proyectos
               SET estado = IF(estado='abierto','cerrado','abierto') WHERE id_proyecto=%s""",
            (id_proyecto,))
    flash("Estado del proyecto actualizado.", "success")
    return redirect(url_for("proyectos.lista"))


def _empresa_actual():
    return query_one('SELECT id_empresa, razon_social FROM empresas WHERE id_usuario=%s',
                     (session['id_usuario'],))


@bp.route('/mis-proyectos')
@roles_required('empresa')
def mis_proyectos():
    empresa = _empresa_actual()
    if not empresa:
        flash('Completa primero el perfil de tu empresa.', 'warning')
        return redirect(url_for('empresas.mi_perfil'))
    filas = query_all('''SELECT p.*, e.razon_social FROM proyectos p
                         JOIN empresas e ON e.id_empresa=p.id_empresa
                         WHERE p.id_empresa=%s ORDER BY p.estado, p.titulo''', (empresa['id_empresa'],))
    return render_template('proyectos_empresa_lista.html', filas=filas, tipos=TIPOS,
                           empresa=empresa)


@bp.route('/mis-proyectos/nuevo', methods=['GET', 'POST'])
@roles_required('empresa')
def nuevo_empresa():
    empresa = _empresa_actual()
    if not empresa:
        flash('Completa primero el perfil de tu empresa.', 'warning')
        return redirect(url_for('empresas.mi_perfil'))
    datos = {'tipo': 'residencia', 'titulo': '', 'descripcion': '', 'cupo': '1'}
    if request.method == 'POST':
        datos = {k: request.form.get(k, '').strip() for k in ('tipo','titulo','descripcion','cupo')}
        errores = []
        if datos['tipo'] not in TIPOS: errores.append('Selecciona un tipo de proyecto válido.')
        if not datos['titulo'] or len(datos['titulo']) > 150: errores.append('El título es obligatorio (máx. 150 caracteres).')
        if not (datos['cupo'].isdigit() and 1 <= int(datos['cupo']) <= 100): errores.append('El cupo debe ser de 1 a 100.')
        if not errores:
            horas = 500 if datos['tipo'] == 'servicio_social' else 600
            execute('''INSERT INTO proyectos (id_empresa,tipo,titulo,descripcion,cupo,horas_requeridas)
                       VALUES (%s,%s,%s,%s,%s,%s)''',
                    (empresa['id_empresa'], datos['tipo'], datos['titulo'], datos['descripcion'] or None,
                     int(datos['cupo']), horas))
            flash('Proyecto enviado y publicado como abierto.', 'success')
            return redirect(url_for('proyectos.mis_proyectos'))
        for m in errores: flash(m, 'danger')
        return render_template('proyectos_empresa_form.html', datos=datos, tipos=TIPOS), 400
    return render_template('proyectos_empresa_form.html', datos=datos, tipos=TIPOS)


@bp.route('/mis-proyectos/<int:id_proyecto>/editar', methods=['GET', 'POST'])
@roles_required('empresa')
def editar_empresa(id_proyecto):
    empresa = _empresa_actual()
    if not empresa: return redirect(url_for('empresas.mi_perfil'))
    actual = query_one('SELECT * FROM proyectos WHERE id_proyecto=%s AND id_empresa=%s',
                       (id_proyecto, empresa['id_empresa']))
    if not actual: abort(404)
    datos = {k: str(actual[k] or '') for k in ('tipo','titulo','descripcion','cupo')}
    if request.method == 'POST':
        datos = {k: request.form.get(k, '').strip() for k in ('tipo','titulo','descripcion','cupo')}
        errores = []
        if datos['tipo'] not in TIPOS: errores.append('Tipo de proyecto no válido.')
        if not datos['titulo'] or len(datos['titulo']) > 150: errores.append('El título es obligatorio (máx. 150 caracteres).')
        if not (datos['cupo'].isdigit() and 1 <= int(datos['cupo']) <= 100): errores.append('El cupo debe ser de 1 a 100.')
        if not errores:
            horas = 500 if datos['tipo'] == 'servicio_social' else 600
            execute('''UPDATE proyectos SET tipo=%s,titulo=%s,descripcion=%s,cupo=%s,horas_requeridas=%s
                       WHERE id_proyecto=%s AND id_empresa=%s''',
                    (datos['tipo'],datos['titulo'],datos['descripcion'] or None,int(datos['cupo']),
                     horas,id_proyecto,empresa['id_empresa']))
            flash('Proyecto actualizado.', 'success')
            return redirect(url_for('proyectos.mis_proyectos'))
        for m in errores: flash(m, 'danger')
        return render_template('proyectos_empresa_form.html', datos=datos, tipos=TIPOS), 400
    return render_template('proyectos_empresa_form.html', datos=datos, tipos=TIPOS)


@bp.route('/mis-proyectos/<int:id_proyecto>/estado', methods=['POST'])
@roles_required('empresa')
def estado_empresa(id_proyecto):
    empresa = _empresa_actual()
    if not empresa: abort(403)
    execute("UPDATE proyectos SET estado=IF(estado='abierto','cerrado','abierto') WHERE id_proyecto=%s AND id_empresa=%s",
            (id_proyecto, empresa['id_empresa']))
    flash('Estado del proyecto actualizado.', 'success')
    return redirect(url_for('proyectos.mis_proyectos'))
