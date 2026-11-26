from django import forms
from .models import Asignatura, Calificacion, Docente, Estudiante, Matricula


class BootstrapForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            clase = "form-select" if isinstance(campo.widget, forms.Select) else "form-control"
            campo.widget.attrs.setdefault("class", clase)


class DocenteForm(BootstrapForm):
    class Meta:
        model = Docente
        fields = ["cedula", "nombres", "apellidos", "email", "telefono", "especialidad"]


class EstudianteForm(BootstrapForm):
    class Meta:
        model = Estudiante
        fields = ["cedula", "nombres", "apellidos", "email", "telefono", "fecha_nacimiento", "carrera"]
        widgets = {"fecha_nacimiento": forms.DateInput(attrs={"type": "date"}, format="%Y-%m-%d")}


class AsignaturaForm(BootstrapForm):
    class Meta:
        model = Asignatura
        fields = ["codigo", "nombre", "creditos", "docente"]


class MatriculaForm(BootstrapForm):
    class Meta:
        model = Matricula
        fields = ["estudiante", "asignatura", "periodo"]


class CalificacionForm(BootstrapForm):
    class Meta:
        model = Calificacion
        fields = ["nota1", "nota2", "examen"]
        widgets = {f: forms.NumberInput(attrs={"step": "0.01", "min": "0", "max": "10"}) for f in fields}
