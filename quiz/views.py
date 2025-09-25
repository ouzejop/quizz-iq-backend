import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.decorators.http import require_GET
from .models import Question
from rapidfuzz import fuzz
import random


@csrf_exempt
@require_POST
def import_questions(request):
    try:
        # Récupération du JSON brut
        data = json.loads(request.body)

        inserted, skipped = 0, 0
        temp_questions = []  # pour stocker les nouvelles questions avant insertion

        for q in data:
            # Vérifie les champs obligatoires
            if not all(k in q for k in ["type", "question", "choices", "answer"]):
                skipped += 1
                continue

            # Normalisation (minuscule + trim)
            q_text = q["question"].strip().lower()
            q_answer = q["answer"].strip().lower()
            q_type = q["type"]

            is_duplicate = False

            # Vérification contre les questions déjà en base
            existing_questions = Question.objects.filter(type=q_type)
            for existing in existing_questions:
                score_q = fuzz.ratio(q_text, existing.question.strip().lower())
                score_a = fuzz.ratio(q_answer, existing.answer.strip().lower())

                if score_q > 85 and score_a > 85:  # 85% = seuil de similarité
                    is_duplicate = True
                    break

            # Vérification contre les questions déjà en attente (dans le même import)
            for temp in temp_questions:
                score_q = fuzz.ratio(q_text, temp["question"])
                score_a = fuzz.ratio(q_answer, temp["answer"])

                if score_q > 85 and score_a > 85:
                    is_duplicate = True
                    break

            if is_duplicate:
                skipped += 1
                continue

            # Ajout en mémoire (pour comparer avec les suivantes)
            temp_questions.append({
                "type": q_type,
                "question": q_text,
                "answer": q_answer
            })

            # Création dans la base
            Question.objects.create(
                type=q_type,
                question=q["question"],
                choices=q["choices"],
                answers=q["answer"],
                difficulty=q.get("difficulty", "medium"),
                category=q.get("category"),
                image=q.get("image", None)
            )
            inserted += 1

        return JsonResponse({
            "message": "Importation terminée ",
            "insérées": inserted,
            "ignorées": skipped
        })

    except Exception as e:
        return JsonResponse({"error": str(e)}, status=500)

from django.conf import settings
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from django_ratelimit.decorators import ratelimit
@api_view(["GET"])
@permission_classes([AllowAny])
@ratelimit(key="ip", rate="5/m", block=True)  # max 5 requêtes par minute par I
def get_questions(request):
    
    """
    API pour récupérer des questions filtrées
    Paramètres attendus :
      - category (str)
      - type (str)
      - difficulty (str)
      - count (int)
    """
    print("API Key envoyée:", request.headers.get("X-API-KEY"))
    print("API Key attendue:", settings.SECRET_API_KEY)

    # Verification de la cle de l'API
    api_key = request.headers.get("X-API-KEY")
    if not api_key or api_key != settings.SECRET_API_KEY:
        return JsonResponse({"error": "Unauthorized"}, status=401)

    # Récupérer les paramètres GET
    category = request.GET.get("category")
    q_type = request.GET.get("type")
    difficulty = request.GET.get("difficulty")
    count = request.GET.get("count")

    try:
        count = int(count) if count else 10
    except ValueError:
        return JsonResponse({"error": "Le paramètre 'count' doit être un entier"}, status=400)

    # Construire le queryset avec filtres dynamiques
    queryset = Question.objects.all()

    if category:
        queryset = queryset.filter(category__iexact=category)
    if q_type:
        queryset = queryset.filter(type__iexact=q_type)
    if difficulty:
        queryset = queryset.filter(difficulty__iexact=difficulty)

    # Mélanger et limiter au nombre demandé
    questions = list(queryset)
    random.shuffle(questions)
    questions = questions[:count]

    # Formatter les données en JSON
    data = [
        {
            "id": q.id,
            "type": q.type,
            "question": q.question,
            "choices": q.choices,
            "answer": q.answer,
            "difficulty": q.difficulty,
            "category": q.category,
            "image": q.image.url if q.image else None,
        }
        for q in questions
    ]

    return JsonResponse({"questions": data}, safe=False)