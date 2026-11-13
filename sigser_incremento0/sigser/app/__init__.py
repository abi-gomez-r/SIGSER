"""Fábrica de la aplicación SIGSER (arquitectura de tres capas).

app/rutas      -> capa de presentación (rutas y formularios)
app/servicios  -> capa de lógica de negocio (permisos, validaciones, seguridad)
app/datos      -> capa de datos (conexión y consultas a MySQL)
"""
from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

csrf = CSRFProtect()


def create_app():
    # Las importaciones van aquí dentro para evitar importaciones circulares
    from app.config import Config
    from app.datos.db import close_db
    from app.rutas import auth, empresas, estudiantes, proyectos

    app = Flask(__name__)
    app.config.from_object(Config)
    csrf.init_app(app)
    app.teardown_appcontext(close_db)

    app.register_blueprint(auth.bp)
    app.register_blueprint(estudiantes.bp)
    app.register_blueprint(empresas.bp)
    app.register_blueprint(proyectos.bp)

    @app.errorhandler(403)
    def prohibido(_e):
        return render_template("403.html"), 403

    return app
