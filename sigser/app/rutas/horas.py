"""Captura diaria de horas por estudiante o empresa, y revisión empresarial."""
from datetime import date
import mysql.connector
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for

from app.datos import horas as datos
from app.servicios.permisos import EMPRESA, ESTUDIANTE, roles_required
from app.servicios.registro import registrar_error, registrar_evento

bp = Blueprint('horas', __name__, url_prefix='/horas')


@bp.route('/')
@roles_required(ESTUDIANTE, EMPRESA)
def inicio():
    rol = session['rol']
    filas = (datos.mis_asignaciones_estudiante(session['id_usuario']) if rol == ESTUDIANTE
             else datos.mis_asignaciones_empresa(session['id_usuario']))
    return render_template('horas_inicio.html', filas=filas, rol=rol)


@bp.route('/<int:id_asignacion>')
@roles_required(ESTUDIANTE, EMPRESA)
def detalle(id_asignacion):
    a = datos.asignacion_autorizada(id_asignacion, session['id_usuario'], session['rol'])
    if not a:
        abort(404)
    return render_template('horas_detalle.html', a=a, filas=datos.registros(id_asignacion),
                           resumen=datos.resumen(id_asignacion), rol=session['rol'], hoy=date.today().isoformat())


@bp.route('/<int:id_asignacion>/agregar', methods=['POST'])
@roles_required(ESTUDIANTE, EMPRESA)
def agregar(id_asignacion):
    if not datos.asignacion_autorizada(id_asignacion, session['id_usuario'], session['rol']):
        abort(404)
    try:
        ok, mensaje = datos.guardar(id_asignacion, session['id_usuario'], session['rol'],
                                   request.form.get('fecha', ''), request.form.get('horas', ''),
                                   request.form.get('actividad', ''))
    except mysql.connector.Error as e:
        registrar_error('horas_guardar', e)
        ok, mensaje = False, 'No fue posible guardar las horas. Verifica la configuración de la base de datos.'
    registrar_evento('horas_captura', id_asignacion=id_asignacion, exito=ok)
    flash(mensaje, 'success' if ok else 'warning')
    return redirect(url_for('horas.detalle', id_asignacion=id_asignacion))


@bp.route('/registros/<int:id_registro>/revisar', methods=['POST'])
@roles_required(EMPRESA)
def revisar(id_registro):
    accion = request.form.get('accion', '')
    if accion not in ('validar', 'rechazar'):
        abort(400)
    try:
        ok, mensaje = datos.revisar(id_registro, session['id_usuario'], accion == 'validar')
    except mysql.connector.Error as e:
        registrar_error('horas_revisar', e)
        ok, mensaje = False, 'No se pudo guardar la revisión.'
    registrar_evento('horas_revision', id_registro=id_registro, accion=accion, exito=ok)
    flash(mensaje, 'success' if ok else 'warning')
    return redirect(url_for('horas.inicio'))
