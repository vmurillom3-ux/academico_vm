from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .forms import MatriculaForm
from .models import Asignatura, Calificacion, Docente, Estudiante, Matricula


def crear_base():
    d = Docente.objects.create(cedula="0911111111", nombres="Ana", apellidos="Pérez", email="a@x.com", especialidad="POO")
    a = Asignatura.objects.create(codigo="POO1", nombre="POO", creditos=4, docente=d)
    e = Estudiante.objects.create(cedula="0922222222", nombres="Luis", apellidos="Mora", email="l@x.com",
                                  fecha_nacimiento="2005-01-01")
    return d, a, e


class ModeloTests(TestCase):
    def setUp(self):
        self.d, self.a, self.e = crear_base()

    def test_matricula_crea_calificacion(self):
        m = Matricula.objects.create(estudiante=self.e, asignatura=self.a, periodo="2026-2")
        self.assertTrue(Calificacion.objects.filter(matricula=m).exists())

    def test_promedio_ponderado_y_estado(self):
        m = Matricula.objects.create(estudiante=self.e, asignatura=self.a)
        c = m.calificacion
        c.nota1, c.nota2, c.examen = Decimal("8"), Decimal("7"), Decimal("9")
        self.assertEqual(c.promedio, Decimal("8.10"))
        self.assertEqual(c.estado, "Aprobado")
        c.nota1 = c.nota2 = c.examen = Decimal("5")
        self.assertEqual(c.estado, "Reprobado")

    def test_matricula_duplicada_invalida(self):
        Matricula.objects.create(estudiante=self.e, asignatura=self.a, periodo="2026-2")
        form = MatriculaForm({"estudiante": self.e.pk, "asignatura": self.a.pk, "periodo": "2026-2"})
        self.assertFalse(form.is_valid())
        with self.assertRaises(IntegrityError), transaction.atomic():
            Matricula.objects.create(estudiante=self.e, asignatura=self.a, periodo="2026-2")


class VistaTests(TestCase):
    def setUp(self):
        self.d, self.a, self.e = crear_base()
        get_user_model().objects.create_user("prof", password="clave12345")

    def test_requiere_login(self):
        r = self.client.get(reverse("estudiante_list"))
        self.assertEqual(r.status_code, 302)
        self.assertIn("/login/", r.url)

    def test_crud_estudiante(self):
        self.client.login(username="prof", password="clave12345")
        datos = dict(cedula="0933333333", nombres="Eva", apellidos="Rios", email="e@x.com", telefono="",
                     fecha_nacimiento="2004-05-05", carrera="Software")
        self.assertEqual(self.client.post(reverse("estudiante_create"), datos).status_code, 302)
        est = Estudiante.objects.get(cedula="0933333333")
        datos["nombres"] = "Evelyn"
        self.client.post(reverse("estudiante_update", args=[est.pk]), datos)
        est.refresh_from_db()
        self.assertEqual(est.nombres, "Evelyn")
        self.client.post(reverse("estudiante_delete", args=[est.pk]))
        self.assertFalse(Estudiante.objects.filter(pk=est.pk).exists())

    def test_cedula_invalida(self):
        self.client.login(username="prof", password="clave12345")
        r = self.client.post(reverse("docente_create"), dict(cedula="123", nombres="X", apellidos="Y", email="z@x.com", especialidad="W"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "10 dígitos")

    def test_no_elimina_docente_con_asignaturas(self):
        self.client.login(username="prof", password="clave12345")
        self.client.post(reverse("docente_delete", args=[self.d.pk]))
        self.assertTrue(Docente.objects.filter(pk=self.d.pk).exists())

    def test_modificar_notas_y_reportes(self):
        self.client.login(username="prof", password="clave12345")
        m = Matricula.objects.create(estudiante=self.e, asignatura=self.a, periodo="2026-2")
        r = self.client.post(reverse("calificacion_update", args=[m.calificacion.pk]), dict(nota1="9", nota2="9", examen="9"))
        self.assertEqual(r.status_code, 302)
        self.assertEqual(Calificacion.objects.get(pk=m.calificacion.pk).promedio, Decimal("9.00"))
        self.assertEqual(self.client.post(reverse("calificacion_update", args=[m.calificacion.pk]), dict(nota1="11", nota2="9", examen="9")).status_code, 200)
        self.assertContains(self.client.get(reverse("reporte_notas")), "Aprobado")
        csv_r = self.client.get(reverse("reporte_notas"), {"export": "csv"})
        self.assertEqual(csv_r["Content-Type"].split(";")[0], "text/csv")
        self.assertContains(self.client.get(reverse("kardex", args=[self.e.pk])), "POO")
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 200)
