"""Fábrica de la aplicación SIGSER (arquitectura de tres capas).

app/rutas      -> capa de presentación (rutas y formularios)
app/servicios  -> capa de lógica de negocio (permisos, validaciones, seguridad)
app/datos      -> capa de datos (conexión y consultas a MySQL)
"""
from pathlib import Path

from flask import Flask, render_template, request, session
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()
EXTENSIONES_LOGO = ("png", "svg", "jpg", "jpeg", "webp")


def _logo_url(app):
    """URL del logo institucional si el archivo ya fue colocado en app/static/img/logo_itsjr.*"""
    from flask import url_for
    for ext in EXTENSIONES_LOGO:
        if (Path(app.static_folder) / "img" / f"logo_itsjr.{ext}").is_file():
            return url_for("static", filename=f"img/logo_itsjr.{ext}")
    return None


def create_app():
    # Las importaciones van aquí dentro para evitar importaciones circulares
    from app.config import Config
    from app.datos.db import close_db
    from app.rutas import auth, empresas, estudiantes, horas, modalidades, proyectos, reportes, usuarios
    from app.servicios.menu import construir_menu
    from app.servicios.registro import configurar_registro

    app = Flask(__name__)
    app.config.from_object(Config)
    configurar_registro(app)
    csrf.init_app(app)
    app.teardown_appcontext(close_db)

    app.register_blueprint(auth.bp)
    app.register_blueprint(usuarios.bp)
    app.register_blueprint(estudiantes.bp)
    app.register_blueprint(empresas.bp)
    app.register_blueprint(proyectos.bp)
    app.register_blueprint(modalidades.bp)
    app.register_blueprint(reportes.bp)
    app.register_blueprint(horas.bp)

    @app.context_processor
    def contexto_global():
        datos = {"logo_url": _logo_url(app)}
        if session.get("id_usuario"):
            datos["menu"] = construir_menu(session.get("rol"), request.path)
        return datos

    @app.after_request
    def cabeceras_de_seguridad(respuesta):
        respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
        respuesta.headers.setdefault("X-Frame-Options", "DENY")
        respuesta.headers.setdefault("Referrer-Policy", "same-origin")
        return respuesta

    def _error(codigo, titulo, mensaje):
        return render_template("error.html", codigo=codigo, titulo=titulo, mensaje=mensaje), codigo

    @app.errorhandler(403)
    def prohibido(_e):
        return _error(403, "Acceso no permitido", "Tu perfil no tiene permiso para ver esta página.")

    @app.errorhandler(404)
    def no_encontrado(_e):
        return _error(404, "Página no encontrada", "La dirección no existe o ya no está disponible.")

    @app.errorhandler(413)
    def muy_grande(_e):
        return _error(413, "Archivo demasiado grande",
                      f"El archivo supera el máximo de {app.config['REPORTE_MAX_MB']} MB.")

    return app
