from django.contrib import admin
from .models import Question
from django import forms
from django.core.exceptions import ValidationError
import json

class QuestionJSONForm(forms.Form):
    json_data = forms.CharField(
        widget=forms.Textarea(attrs={"rows": 15, "cols": 120}),
        help_text="Collez ici un JSON contenant vos questions."
    )


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ("id", "type", "question", "difficulty", "category")
    search_fields = ("question", "type", "answer")
    list_filter = ("type", "difficulty", "category")

    change_list_template = "admin/quiz/question_changelist.html"

    def get_urls(self):
        from django.urls import path
        urls = super().get_urls()
        custom_urls = [
            path("import-json/", self.admin_site.admin_view(self.import_json), name="quiz_question_import_json"),
        ]
        return custom_urls + urls

    def import_json(self, request):
        from django.shortcuts import render, redirect
        from django.contrib import messages
        from rapidfuzz import fuzz

        if request.method == "POST":
            form = QuestionJSONForm(request.POST)
            if form.is_valid():
                try:
                    data = json.loads(form.cleaned_data["json_data"])
                    inserted, skipped = 0, 0
                    temp_questions = []

                    for q in data:
                        if not all(k in q for k in ["type", "question", "choices", "answers"]):
                            skipped += 1
                            continue

                        q_text = q["question"].strip().lower()
                        q_answers = [a.strip().lower() for a in q["answers"] ]
                        q_type = q["type"]

                        is_duplicate = False
                        existing_questions = Question.objects.filter(type=q_type)

                        for existing in existing_questions:
                            score_q = fuzz.ratio(q_text, existing.question.strip().lower())
                            for existing_answer in existing.answers:
                                score_a = fuzz.ratio(q_answers[0], existing_answer.strip().lower())  # ex. on prend juste la première pour simplifier
                                if score_q > 85 and score_a > 85:
                                    is_duplicate = True
                                    break
                            if score_q > 85 and score_a > 85:
                                is_duplicate = True
                                break

                        for temp in temp_questions:
                            score_q = fuzz.ratio(q_text, temp["question"])
                            for existing_answer in existing.answers:
                                score_a = fuzz.ratio(q_answers[0], existing_answer.strip().lower())  # ex. on prend juste la première pour simplifier
                                if score_q > 85 and score_a > 85:
                                    is_duplicate = True
                                    break
                            if score_q > 85 and score_a > 85:
                                is_duplicate = True
                                break

                        if is_duplicate:
                            skipped += 1
                            continue

                        temp_questions.append({
                            "type": q_type,
                            "question": q_text,
                            "answers": q_answers
                        })

                        Question.objects.create(
                            type=q_type,
                            question=q["question"],
                            choices=q["choices"],
                            answers=q["answers"],
                            difficulty=q.get("difficulty", "medium"),
                            category=q.get("category", "qi"),
                            image=q.get("image", None)
                        )
                        inserted += 1

                    messages.success(request, f"Import terminé : {inserted} insérées, {skipped} ignorées")
                    return redirect("..")

                except Exception as e:
                    messages.error(request, f"Erreur lors de l'import : {str(e)}")
        else:
            form = QuestionJSONForm()

        context = {
            "form": form,
            "title": "Importer des questions depuis un JSON",
        }
        return render(request, "admin/quiz/import_json.html", context)