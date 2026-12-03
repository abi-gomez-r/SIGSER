"""Tarjetas del panel de inicio según el rol."""
from flask import url_for

from app.datos import estudiantes as datos_est
from app.datos import panel as datos_panel
from app.datos import reportes as datos_rep
from app.datos import solicitudes as datos_sol
from app.servicios.modalidades import MODALIDADES
from app.servicios.permisos import (ADMINISTRADOR, COORDINADOR, ESTUDIANTE, JEFE_CARRERA,
                                    PERSONAL_ADMIN, EMPRESA)


def _t(titulo, valor, detalle, icono, url=None, color="azul"):
    return {"titulo": titulo, "valor": valor, "detalle": detalle, "icono": icono, "url": url, "color": color}


def construir_panel(rol, id_usuario):
    tarjetas, aviso = [], None
    if rol == ESTUDIANTE:
        id_est = datos_est.id_estudiante_de_usuario(id_usuario)
        for slug, m in MODALIDADES.items():
            r = datos_panel.resumen_de_estudiante(id_est, m["tipo"]) if id_est else None
            valor = (r["asignacion"] if r and r["asignacion"] else "Sin asignación")
            detalle = f"{r['postulaciones']} postulación(es) · {r['reportes']} reporte(s)" if r else ""
            tarjetas.append(_t(m["nombre"], valor, detalle, m["icono"], url_for("modalidades.hub", modalidad=slug)))
    elif rol in (COORDINADOR, JEFE_CARRERA, PERSONAL_ADMIN):
        for slug, m in MODALIDADES.items():
            c = datos_sol.conteos(m["tipo"])
            por_revisar = c.get("enviada", 0) + c.get("en_revision", 0)
            tarjetas.append(_t(f"{m['nombre']}: postulaciones", por_revisar, "por revisar", m["icono"],
                               url_for("modalidades.hub", modalidad=slug)))
        if rol in (COORDINADOR, PERSONAL_ADMIN):
            for slug, m in MODALIDADES.items():
                tarjetas.append(_t(f"{m['nombre']}: reportes", datos_rep.contar_pendientes(m["tipo"]),
                                   "pendientes de revisión", "bi-file-earmark-pdf-fill",
                                   url_for("reportes.lista", modalidad=slug), "dorado"))
        tarjetas.append(_t("Estudiantes registrados", datos_panel.total_estudiantes(), "en el sistema",
                           "bi-mortarboard-fill", url_for("estudiantes.lista"), "verde"))
    elif rol == ADMINISTRADOR:
        c = datos_panel.cuentas()
        tarjetas.append(_t("Cuentas activas", int(c["activas"]), f"de {c['total']} registradas",
                           "bi-person-check-fill", url_for("usuarios.lista")))
        tarjetas.append(_t("Contraseña temporal", int(c["temporales"]), "cuentas que aún deben cambiarla",
                           "bi-key-fill", url_for("usuarios.lista"), "dorado"))
    elif rol == EMPRESA:
        tarjetas.append(_t("Proyectos disponibles", "Consultar",
                           "Consulta las oportunidades abiertas de servicio social y residencias",
                           "bi-kanban-fill", url_for("proyectos.lista")))
    else:
        aviso = "Tu perfil no tiene funciones disponibles por ahora."
    return {"tarjetas": tarjetas, "aviso": aviso}
