import csv

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, ListView, TemplateView, UpdateView

from .forms import AsignaturaForm, CalificacionForm, DocenteForm, EstudianteForm, MatriculaForm
from .models import Asignatura, Calificacion, Docente, Estudiante, Matricula


def _valor(obj, ruta):
    """Resuelve rutas como 'matricula.estudiante' y formatea el valor para la tabla."""
    for parte in ruta.split("."):
        obj = getattr(obj, parte)
    if obj is None or obj == "":
        return "-"
    return obj


def make_crud(modelo, formulario, singular, plural, base, columnas, busqueda, relaciones=(), permite_crear=True):
    """Genera las 4 vistas CRUD (consulta, creación, modificación, eliminación) de un modelo."""
    lista_url = reverse_lazy(f"{base}_list")

    class Lista(LoginRequiredMixin, ListView):
        model = modelo
        template_name = "crud/list.html"
        paginate_by = 10

        def get_queryset(self):
            qs = modelo.objects.select_related(*relaciones) if relaciones else modelo.objects.all()
            q = self.request.GET.get("q", "").strip()
            if q:
                filtro = Q()
                for campo in busqueda:
                    filtro |= Q(**{f"{campo}__icontains": q})
                qs = qs.filter(filtro)
            return qs

        def get_context_data(self, **kwargs):
            ctx = super().get_context_data(**kwargs)
            ctx["filas"] = [
                {
                    "valores": [_valor(o, ruta) for _, ruta in columnas],
                    "editar": reverse(f"{base}_update", args=[o.pk]),
                    "eliminar": reverse(f"{base}_delete", args=[o.pk]) if permite_crear else None,
                    "obj": o,
                }
                for o in ctx["object_list"]
            ]
            ctx.update(
                titulo=plural, encabezados=[n for n, _ in columnas], base=base, q=self.request.GET.get("q", ""),
                crear=reverse(f"{base}_create") if permite_crear else None, singular=singular,
            )
            return ctx

    class Crear(LoginRequiredMixin, SuccessMessageMixin, CreateView):
        model = modelo
        form_class = formulario
        template_name = "crud/form.html"
        success_url = lista_url
        success_message = f"{singular} creado correctamente."
        extra_context = {"titulo": f"Nuevo {singular.lower()}", "volver": lista_url}

    class Editar(LoginRequiredMixin, SuccessMessageMixin, UpdateView):
        model = modelo
        form_class = formulario
        template_name = "crud/form.html"
        success_url = lista_url
        success_message = f"{singular} actualizado correctamente."
        extra_context = {"titulo": f"Editar {singular.lower()}", "volver": lista_url}

    class Eliminar(LoginRequiredMixin, DeleteView):
        model = modelo
        template_name = "crud/confirm_delete.html"
        success_url = lista_url
        extra_context = {"titulo": f"Eliminar {singular.lower()}", "volver": lista_url}

        def form_valid(self, form):
            try:
                respuesta = super().form_valid(form)
                messages.success(self.request, f"{singular} eliminado correctamente.")
                return respuesta
            except ProtectedError:
                messages.error(self.request, "No se puede eliminar: tiene registros relacionados (matrículas o asignaturas).")
                return redirect(lista_url)

    return Lista, Crear, Editar, Eliminar


# --- CRUD de mantenimiento: docentes, estudiantes, asignaturas ---
DocenteLista, DocenteCrear, DocenteEditar, DocenteEliminar = make_crud(
    Docente, DocenteForm, "Docente", "Docentes", "docente",
    [("Cédula", "cedula"), ("Apellidos", "apellidos"), ("Nombres", "nombres"), ("Correo", "email"), ("Especialidad", "especialidad")],
    ["cedula", "nombres", "apellidos", "email", "especialidad"],
)
EstudianteLista, EstudianteCrear, EstudianteEditar, EstudianteEliminar = make_crud(
    Estudiante, EstudianteForm, "Estudiante", "Estudiantes", "estudiante",
    [("Cédula", "cedula"), ("Apellidos", "apellidos"), ("Nombres", "nombres"), ("Correo", "email"), ("Carrera", "carrera")],
    ["cedula", "nombres", "apellidos", "email", "carrera"],
)
AsignaturaLista, AsignaturaCrear, AsignaturaEditar, AsignaturaEliminar = make_crud(
    Asignatura, AsignaturaForm, "Asignatura", "Asignaturas", "asignatura",
    [("Código", "codigo"), ("Nombre", "nombre"), ("Créditos", "creditos"), ("Docente", "docente")],
    ["codigo", "nombre", "docente__apellidos", "docente__nombres"], relaciones=["docente"],
)

# --- CRUD transaccional: matrículas y calificaciones ---
MatriculaLista, MatriculaCrear, MatriculaEditar, MatriculaEliminar = make_crud(
    Matricula, MatriculaForm, "Matrícula", "Matrículas", "matricula",
    [("Estudiante", "estudiante"), ("Asignatura", "asignatura"), ("Periodo", "periodo"), ("Fecha", "fecha")],
    ["estudiante__apellidos", "estudiante__nombres", "asignatura__nombre", "asignatura__codigo", "periodo"],
    relaciones=["estudiante", "asignatura"],
)
# Las calificaciones se crean al matricular; aquí solo se consultan y modifican.
CalificacionLista, _c, CalificacionEditar, _e = make_crud(
    Calificacion, CalificacionForm, "Calificación", "Calificaciones", "calificacion",
    [("Estudiante", "matricula.estudiante"), ("Asignatura", "matricula.asignatura"), ("Periodo", "matricula.periodo"),
     ("P1", "nota1"), ("P2", "nota2"), ("Examen", "examen"), ("Promedio", "promedio"), ("Estado", "estado")],
    ["matricula__estudiante__apellidos", "matricula__estudiante__nombres", "matricula__asignatura__nombre", "matricula__periodo"],
    relaciones=["matricula__estudiante", "matricula__asignatura"], permite_crear=False,
)


class Dashboard(LoginRequiredMixin, TemplateView):
    template_name = "dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        califs = list(Calificacion.objects.select_related("matricula__estudiante", "matricula__asignatura"))
        aprobados = sum(1 for c in califs if c.estado == "Aprobado")
        ctx.update(
            n_estudiantes=Estudiante.objects.count(), n_docentes=Docente.objects.count(),
            n_asignaturas=Asignatura.objects.count(), n_matriculas=Matricula.objects.count(),
            aprobados=aprobados, reprobados=len(califs) - aprobados,
            mejores=sorted(califs, key=lambda c: c.promedio, reverse=True)[:5],
        )
        return ctx


class ReporteNotas(LoginRequiredMixin, View):
    """Consulta y reporte de calificaciones por asignatura y periodo (con exportación CSV)."""

    def get(self, request):
        asignatura = request.GET.get("asignatura", "")
        periodo = request.GET.get("periodo", "").strip()
        qs = Calificacion.objects.select_related("matricula__estudiante", "matricula__asignatura")
        if asignatura:
            qs = qs.filter(matricula__asignatura_id=asignatura)
        if periodo:
            qs = qs.filter(matricula__periodo=periodo)
        califs = list(qs)

        if request.GET.get("export") == "csv":
            resp = HttpResponse(content_type="text/csv; charset=utf-8")
            resp["Content-Disposition"] = 'attachment; filename="reporte_notas.csv"'
            resp.write("\ufeff")
            w = csv.writer(resp)
            w.writerow(["Estudiante", "Asignatura", "Periodo", "P1", "P2", "Examen", "Promedio", "Estado"])
            for c in califs:
                m = c.matricula
                w.writerow([m.estudiante, m.asignatura, m.periodo, c.nota1, c.nota2, c.examen, c.promedio, c.estado])
            return resp

        aprobados = sum(1 for c in califs if c.estado == "Aprobado")
        promedio = round(sum(c.promedio for c in califs) / len(califs), 2) if califs else None
        return render(request, "reportes/notas.html", {
            "califs": califs, "asignaturas": Asignatura.objects.all(), "asignatura_sel": asignatura, "periodo": periodo,
            "total": len(califs), "aprobados": aprobados, "reprobados": len(califs) - aprobados, "promedio_general": promedio,
        })


class Kardex(LoginRequiredMixin, View):
    """Historial académico de un estudiante."""

    def get(self, request, pk):
        est = get_object_or_404(Estudiante, pk=pk)
        califs = Calificacion.objects.filter(matricula__estudiante=est).select_related("matricula__asignatura__docente")
        promedio = round(sum(c.promedio for c in califs) / len(califs), 2) if califs else None
        return render(request, "reportes/kardex.html", {"est": est, "califs": califs, "promedio": promedio})
