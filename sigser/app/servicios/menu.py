"""Menú lateral por rol. Solo MUESTRA lo que corresponde; los permisos reales se verifican
en el servidor en cada ruta (app/servicios/permisos.py)."""
from flask import url_for

from app.servicios.modalidades import MODALIDADES
from app.servicios.permisos import (ADMINISTRADOR, COORDINADOR, ESTUDIANTE, JEFE_CARRERA,
                                    PERSONAL_ADMIN, EMPRESA)

CON_MODALIDADES = (ESTUDIANTE, COORDINADOR, JEFE_CARRERA, PERSONAL_ADMIN, EMPRESA)
CON_REPORTES = (ESTUDIANTE, COORDINADOR, PERSONAL_ADMIN)  # el jefe de carrera no los revisa


def _item(etiqueta, icono, url, ruta_actual, exacto=False):
    activo = ruta_actual == url if exacto else ruta_actual.startswith(url)
    return {"etiqueta": etiqueta, "icono": icono, "url": url, "activo": activo}


def construir_menu(rol, ruta_actual):
    secciones = [{"titulo": None,
                  "items": [_item("Inicio", "bi-house-door-fill", url_for("auth.panel"), ruta_actual, True)]}]
    if rol in CON_MODALIDADES:
        for slug, m in MODALIDADES.items():
            etiqueta = "Proyectos y postulaciones" if rol == ESTUDIANTE else "Postulaciones"
            items = [_item(etiqueta, m["icono"], url_for("modalidades.hub", modalidad=slug), ruta_actual, True)]
            if rol in CON_REPORTES:
                items.append(_item("Reportes de avance", "bi-file-earmark-pdf-fill",
                                   url_for("reportes.lista", modalidad=slug), ruta_actual))
            secciones.append({"titulo": m["nombre"], "items": items})
    if rol in (ESTUDIANTE, EMPRESA):
        secciones.append({"titulo": "Control de horas", "items": [
            _item("Bitácora diaria", "bi-clock-history", url_for("horas.inicio"), ruta_actual)
        ]})
    gestion = []
    if rol in (PERSONAL_ADMIN, COORDINADOR, JEFE_CARRERA):
        gestion.append(_item("Estudiantes", "bi-mortarboard-fill", url_for("estudiantes.lista"), ruta_actual))
    if rol in (PERSONAL_ADMIN, COORDINADOR, ADMINISTRADOR):
        gestion.append(_item("Empresas", "bi-buildings-fill", url_for("empresas.lista"), ruta_actual))
        gestion.append(_item("Gestión de proyectos", "bi-kanban-fill", url_for("proyectos.lista"), ruta_actual))
    if rol == ADMINISTRADOR:
        gestion.append(_item("Cuentas de usuario", "bi-person-gear", url_for("usuarios.lista"), ruta_actual))
    if gestion:
        secciones.append({"titulo": "Gestión", "items": gestion})
    cuenta = []
    if rol == ESTUDIANTE:
        cuenta.append(_item("Mi perfil", "bi-person-vcard-fill", url_for("estudiantes.mi_perfil"), ruta_actual))
    if rol == EMPRESA:
        cuenta.append(_item("Mi perfil empresarial", "bi-building", url_for("empresas.mi_perfil"), ruta_actual))
        cuenta.append(_item("Mis proyectos", "bi-kanban-fill", url_for("proyectos.mis_proyectos"), ruta_actual))
        cuenta.append(_item("Postulaciones recibidas", "bi-people-fill", url_for("empresas.mis_postulaciones"), ruta_actual))
        cuenta.append(_item("Ver oportunidades", "bi-search", url_for("proyectos.lista"), ruta_actual))
    cuenta.append(_item("Cambiar contraseña", "bi-key-fill", url_for("auth.cambiar_password"), ruta_actual))
    secciones.append({"titulo": "Mi cuenta", "items": cuenta})
    return secciones
