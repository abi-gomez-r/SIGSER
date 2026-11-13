from flask import Flask, render_template
from flask_wtf.csrf import CSRFProtect

import auth
import empresas
import estudiantes
import proyectos
from config import Config
from db import close_db

csrf = CSRFProtect()


def create_app():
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


if __name__ == "__main__":
    create_app().run(debug=True)
