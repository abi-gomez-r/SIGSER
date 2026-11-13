import mysql.connector
from flask import current_app, g


def get_db():
    """Una conexión por petición, reutilizada dentro de la misma."""
    if "db" not in g:
        g.db = mysql.connector.connect(**current_app.config["DB_CONFIG"])
    return g.db


def query_one(sql, params=()):
    cur = get_db().cursor(dictionary=True)
    cur.execute(sql, params)
    row = cur.fetchone()
    cur.close()
    return row


def query_all(sql, params=()):
    cur = get_db().cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return rows


def close_db(exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()
