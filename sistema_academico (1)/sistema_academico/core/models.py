from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator, RegexValidator
from django.db import models

validar_cedula = RegexValidator(r"^\d{10}$", "La cédula debe tener exactamente 10 dígitos.")
validar_nota = [MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("10"))]


class Persona(models.Model):
    """Clase base abstracta: datos comunes de estudiantes y docentes (herencia)."""

    cedula = models.CharField("Cédula", max_length=10, unique=True, validators=[validar_cedula])
    nombres = models.CharField(max_length=80)
    apellidos = models.CharField(max_length=80)
    email = models.EmailField("Correo electrónico", unique=True)
    telefono = models.CharField("Teléfono", max_length=15, blank=True)

    class Meta:
        abstract = True
        ordering = ["apellidos", "nombres"]

    @property
    def nombre_completo(self):
        return f"{self.apellidos} {self.nombres}"

    def __str__(self):
        return self.nombre_completo


class Docente(Persona):
    especialidad = models.CharField(max_length=100)

    class Meta(Persona.Meta):
        verbose_name_plural = "docentes"


class Estudiante(Persona):
    fecha_nacimiento = models.DateField("Fecha de nacimiento")
    carrera = models.CharField(max_length=100, default="Software")

    class Meta(Persona.Meta):
        verbose_name_plural = "estudiantes"


class Asignatura(models.Model):
    codigo = models.CharField("Código", max_length=10, unique=True)
    nombre = models.CharField(max_length=100)
    creditos = models.PositiveSmallIntegerField("Créditos", validators=[MinValueValidator(1), MaxValueValidator(10)])
    docente = models.ForeignKey(Docente, on_delete=models.PROTECT, related_name="asignaturas")

    class Meta:
        ordering = ["codigo"]

    def __str__(self):
        return f"{self.codigo} - {self.nombre}"


class Matricula(models.Model):
    estudiante = models.ForeignKey(Estudiante, on_delete=models.CASCADE, related_name="matriculas")
    asignatura = models.ForeignKey(Asignatura, on_delete=models.PROTECT, related_name="matriculas")
    periodo = models.CharField(max_length=10, default="2026-2", help_text="Ejemplo: 2026-2")
    fecha = models.DateField("Fecha de matrícula", auto_now_add=True)

    class Meta:
        ordering = ["-fecha", "estudiante"]
        unique_together = ("estudiante", "asignatura", "periodo")

    def __str__(self):
        return f"{self.estudiante} → {self.asignatura} ({self.periodo})"

    def save(self, *args, **kwargs):
        creada = self.pk is None
        super().save(*args, **kwargs)
        if creada:  # al matricular se genera la ficha de calificaciones
            Calificacion.objects.get_or_create(matricula=self)


class Calificacion(models.Model):
    NOTA_MINIMA = Decimal("7.00")

    matricula = models.OneToOneField(Matricula, on_delete=models.CASCADE, related_name="calificacion")
    nota1 = models.DecimalField("Parcial 1 (30%)", max_digits=4, decimal_places=2, default=0, validators=validar_nota)
    nota2 = models.DecimalField("Parcial 2 (30%)", max_digits=4, decimal_places=2, default=0, validators=validar_nota)
    examen = models.DecimalField("Examen final (40%)", max_digits=4, decimal_places=2, default=0, validators=validar_nota)

    class Meta:
        ordering = ["matricula__estudiante__apellidos"]

    @property
    def promedio(self):
        total = self.nota1 * Decimal("0.3") + self.nota2 * Decimal("0.3") + self.examen * Decimal("0.4")
        return total.quantize(Decimal("0.01"))

    @property
    def estado(self):
        return "Aprobado" if self.promedio >= self.NOTA_MINIMA else "Reprobado"

    def __str__(self):
        return f"{self.matricula} = {self.promedio}"
