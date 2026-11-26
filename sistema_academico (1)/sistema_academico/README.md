# Sistema académico en Django — POO, Práctica 4

Gestiona estudiantes, docentes, asignaturas, matrículas y calificaciones (CRUD de mantenimiento y transaccional, con consultas y reportes).

## Ejecución
```bash
pip install django
python manage.py migrate          # opcional: db.sqlite3 ya viene con datos de ejemplo
python manage.py cargar_datos     # opcional: recarga datos y crea el usuario admin
python manage.py runserver
```
Abrir http://127.0.0.1:8000 — usuario `admin`, contraseña `admin12345` (solo para desarrollo).
Pruebas: `python manage.py test` (8 pruebas).

## Estructura (POO aplicada)
- `core/models.py`: `Persona` (clase abstracta, herencia) → `Docente`, `Estudiante`; `Asignatura`, `Matricula`, `Calificacion`. `Matricula.save()` crea su ficha de calificaciones; `Calificacion.promedio` y `.estado` son propiedades (P1 30 %, P2 30 %, examen 40 %; aprueba con 7,00).
- `core/forms.py`: `BootstrapForm` base reutilizada por todos los formularios.
- `core/views.py`: `make_crud()` genera las vistas basadas en clases (consulta con búsqueda y paginación, creación, modificación, eliminación). Reportes: notas por asignatura/periodo con CSV, e historial por estudiante.
- `core/templates/`: HTML + Bootstrap 5.
- `core/tests.py`: pruebas de modelos, validaciones, CRUD, permisos y reportes.

## Reglas de negocio
- Cédula de 10 dígitos, notas entre 0 y 10, correo y cédula únicos.
- No se repite una matrícula (estudiante + asignatura + periodo).
- No se elimina un docente con asignaturas ni una asignatura con matrículas (PROTECT).
- Todas las pantallas exigen iniciar sesión.

## Uso de IA (pasos 6 y 7 de la guía)
Se usó un asistente de IA para generar el código base, revisar la estructura y proponer pruebas. Cada propuesta se validó antes de incorporarla: se ejecutaron `makemigrations`, `migrate`, `check` y las 8 pruebas automáticas, y se recorrieron todas las pantallas con datos de ejemplo.
