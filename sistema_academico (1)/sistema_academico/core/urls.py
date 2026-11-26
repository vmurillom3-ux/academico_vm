from django.contrib.auth import views as auth_views
from django.urls import path

from . import views as v

urlpatterns = [
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("", v.Dashboard.as_view(), name="dashboard"),
    path("reportes/notas/", v.ReporteNotas.as_view(), name="reporte_notas"),
    path("estudiantes/<int:pk>/kardex/", v.Kardex.as_view(), name="kardex"),
]

for base, nombre in [("docente", "Docente"), ("estudiante", "Estudiante"), ("asignatura", "Asignatura"), ("matricula", "Matricula")]:
    plural = base + "s"
    urlpatterns += [
        path(f"{plural}/", getattr(v, f"{nombre}Lista").as_view(), name=f"{base}_list"),
        path(f"{plural}/nuevo/", getattr(v, f"{nombre}Crear").as_view(), name=f"{base}_create"),
        path(f"{plural}/<int:pk>/editar/", getattr(v, f"{nombre}Editar").as_view(), name=f"{base}_update"),
        path(f"{plural}/<int:pk>/eliminar/", getattr(v, f"{nombre}Eliminar").as_view(), name=f"{base}_delete"),
    ]

urlpatterns += [
    path("calificaciones/", v.CalificacionLista.as_view(), name="calificacion_list"),
    path("calificaciones/<int:pk>/editar/", v.CalificacionEditar.as_view(), name="calificacion_update"),
]
