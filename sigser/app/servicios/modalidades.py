"""Las dos modalidades del sistema. En la URL se usa el 'slug'; en la base, el 'tipo' de proyecto."""
MODALIDADES = {
    "servicio-social": {"tipo": "servicio_social", "nombre": "Servicio social", "icono": "bi-people-fill"},
    "residencias": {"tipo": "residencia", "nombre": "Residencias profesionales", "icono": "bi-building-fill"},
}
SLUGS = tuple(MODALIDADES)
# Para el convertidor de rutas de Flask: <any(servicio-social,residencias):modalidad>
CONVERTIDOR = "any(" + ",".join(repr(s) for s in SLUGS) + ")"  # los guiones exigen comillas


def datos_de(slug):
    return MODALIDADES[slug]
