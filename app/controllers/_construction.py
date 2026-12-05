"""
Ayuda temporal: muestra una página "en construcción" con las tareas
pendientes de cada responsable. BORRAR cuando todas las rutas estén listas.
"""
from flask import render_template


def under_construction(title, owner, tasks):
    return render_template("_construction.html", title=title, owner=owner, tasks=tasks)
