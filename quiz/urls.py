from django.urls import path
from . import views

urlpatterns = [
    path("import-questions/", views.import_questions),
    #path("generate-test/", views.generate_test),
    #path("generate-quizz/", views.generate_quizz),
    path("get-questions/", views.get_questions, name="get_questions"),
]
