from django.contrib import admin
from .models import Asignatura, Calificacion, Docente, Estudiante, Matricula

for m in (Docente, Estudiante, Asignatura, Matricula, Calificacion):
    admin.site.register(m)
