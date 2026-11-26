import random
from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from core.models import Asignatura, Docente, Estudiante, Matricula


class Command(BaseCommand):
    help = "Carga datos de ejemplo y crea el usuario administrador (admin / admin12345)."

    def handle(self, *args, **opts):
        User = get_user_model()
        if not User.objects.filter(username="admin").exists():
            User.objects.create_superuser("admin", "admin@example.com", "admin12345")

        docentes = [
            ("0912345678", "Daniel", "Vera Paredes", "dvera@example.com", "Programación"),
            ("0923456789", "María", "Soto Alvarado", "msoto@example.com", "Bases de datos"),
            ("0934567890", "Carlos", "Mora Intriago", "cmora@example.com", "Ingeniería de software"),
        ]
        objs_d = [Docente.objects.get_or_create(cedula=c, defaults=dict(nombres=n, apellidos=a, email=e, especialidad=s))[0]
                  for c, n, a, e, s in docentes]

        materias = [("POO101", "Programación Orientada a Objetos", 4), ("BD201", "Bases de Datos", 4),
                    ("IS301", "Ingeniería de Software", 3), ("WEB202", "Desarrollo Web", 3)]
        objs_a = [Asignatura.objects.get_or_create(codigo=c, defaults=dict(nombre=n, creditos=cr, docente=objs_d[i % 3]))[0]
                  for i, (c, n, cr) in enumerate(materias)]

        nombres = [("Ana", "Zambrano Loor"), ("Luis", "Cedeño Pin"), ("Rosa", "Villamar Tigua"), ("Pedro", "Macías Bravo"),
                   ("Lucía", "Burgos Ponce"), ("Jorge", "Alvarado Reyes"), ("Camila", "Ortiz Salas"), ("Mateo", "Yagual Mero")]
        rnd = random.Random(2026)
        for i, (n, a) in enumerate(nombres):
            est, _ = Estudiante.objects.get_or_create(
                cedula=f"09{i + 1:08d}",
                defaults=dict(nombres=n, apellidos=a, email=f"{n.lower().replace('í','i')}{i}@example.com",
                              fecha_nacimiento=date(2004 + i % 3, 1 + i, 10 + i), carrera="Software"))
            for asig in rnd.sample(objs_a, 3):
                m, creada = Matricula.objects.get_or_create(estudiante=est, asignatura=asig, periodo="2026-2")
                if creada:
                    c = m.calificacion
                    c.nota1, c.nota2, c.examen = (round(rnd.uniform(4.5, 10), 2) for _ in range(3))
                    c.save()
        self.stdout.write(self.style.SUCCESS("Datos de ejemplo cargados. Usuario: admin / admin12345"))
