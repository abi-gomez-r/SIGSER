# Estrategia de ramas y control de versiones (GitFlow)

Decidida por el equipo; cumple el checklist (Herramientas obligatorias: Git). En los ejemplos, `PRY-23` es solo el ejemplo del checklist: **sustituir por la clave real de Jira**. No se debe inventar ninguna clave.

## Ramas
| Rama | Uso | Reglas |
|---|---|---|
| `main` | Versión estable y entregable | Protegida: no se sube directo; solo entra por Pull Request |
| `develop` | Integración del trabajo | Protegida igual que `main` |
| `feature/PRY-23-descripcion-corta` | Una funcionalidad o tarea | Sale de `develop`; vuelve a `develop` por PR |
| `hotfix/PRY-45-descripcion-corta` | Corrección urgente sobre lo ya entregado | Sale de `main`; vuelve a `main` y a `develop` |
| `release/x.y.z` (opcional) | Congelar una entrega antes de etiquetar | Sale de `develop`; vuelve a `main` y `develop` |

## Pull Requests
- Todo cambio entra por PR con al menos **una aprobación de otra integrante** (no de quien lo escribió).
- El título y la rama llevan la clave de Jira. El PR describe qué cambia, qué requisito (RF/RNF) atiende y qué pruebas se ejecutaron.
- No se aprueba un PR si falla `python -m pytest`.

## Commits (Conventional Commits + clave de Jira)
Formato: `tipo(CLAVE): descripción en minúsculas`. Tipos: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`.
Ejemplos: `feat(PRY-23): agrega registro de usuarios`, `fix(PRY-31): corrige validación de horas`.
Commits pequeños y atómicos. Participan todas las integrantes.

## Versiones
SemVer `MAYOR.MENOR.PARCHE`. Cada entrega se etiqueta en `main` (`v0.1.0`, `v1.0.0`) con su release y notas (`CHANGELOG.md`).

## Qué nunca se sube
`.env`, contraseñas, tokens, respaldos (`respaldos/`) y documentos de `almacenamiento/`. Ya están en `.gitignore`.

## Puesta en marcha (pendiente del equipo)
1. Crear el repositorio en GitHub o GitLab (privado) e invitar a la docente como colaboradora.
2. Subir este proyecto a `main`, crear `develop` y activar la protección de ambas ramas.
3. Crear el proyecto en Jira y usar su clave real en ramas y commits.
