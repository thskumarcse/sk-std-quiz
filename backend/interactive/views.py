import io
import socket

import qrcode
import qrcode.image.svg
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponse
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdminOrFacultyRole
from interactive.models import (
    InteractiveOption,
    InteractiveQuestion,
    InteractiveQuiz,
    InteractiveResponse,
    new_join_code,
    option_label,
)
from interactive.serializers import InteractiveQuizWriteSerializer


def quiz_queryset(user):
    queryset = InteractiveQuiz.objects.prefetch_related("questions__options")
    if user.role == User.Role.ADMIN:
        return queryset
    return queryset.filter(created_by=user)


def serialize_quiz(quiz, include_questions=False):
    payload = {
        "id": quiz.id,
        "title": quiz.title,
        "status": quiz.status,
        "current_index": quiz.current_index,
        "answer_revealed": quiz.answer_revealed,
        "question_count": quiz.questions.count(),
        "created_by_name": quiz.created_by.full_name,
    }
    if include_questions:
        payload["questions"] = [
            {
                "id": question.id,
                "order": question.order,
                "question_text": question.question_text,
                "answer_view": question.answer_view,
                "answer_revealed": question.answer_revealed,
                "options": [
                    {
                        "id": option.id,
                        "label": option.label,
                        "option_text": option.option_text,
                    }
                    for option in question.options.all()
                ],
            }
            for question in quiz.questions.all()
        ]
    return payload


def save_questions(quiz, questions):
    quiz.questions.all().delete()
    for index, item in enumerate(questions, start=1):
        question = InteractiveQuestion.objects.create(
            quiz=quiz,
            order=index,
            question_text=item["question_text"],
            answer_view=item.get("answer_view", ""),
        )
        InteractiveOption.objects.bulk_create(
            [
                InteractiveOption(
                    question=question,
                    order=option_index,
                    label=option_label(option_index - 1),
                    option_text=option["option_text"],
                )
                for option_index, option in enumerate(item["options"], start=1)
            ]
        )
    if quiz.current_index >= len(questions):
        quiz.current_index = 0
        quiz.save(update_fields=["current_index", "updated_at"])


def quiz_questions(quiz):
    return list(quiz.questions.all())


def question_at(quiz, index):
    questions = quiz_questions(quiz)
    if not questions:
        return None
    if index < 0 or index >= len(questions):
        return None
    return questions[index]


def current_question(quiz):
    questions = quiz_questions(quiz)
    if not questions:
        return None
    index = min(quiz.current_index, len(questions) - 1)
    return questions[index]


def parse_index(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def question_results(question):
    counts = {
        row["option_id"]: row["total"]
        for row in question.responses.values("option_id").annotate(total=Count("id"))
    }
    options = []
    total = 0
    for option in question.options.all():
        count = counts.get(option.id, 0)
        total += count
        options.append(
            {
                "id": option.id,
                "label": option.label,
                "option_text": option.option_text,
                "count": count,
            }
        )
    for option in options:
        option["percentage"] = round((option["count"] / total) * 100, 1) if total else 0
    return {
        "id": question.id,
        "order": question.order,
        "question_text": question.question_text,
        "answer_view": question.answer_view,
        "answer_revealed": question.answer_revealed,
        "options": options,
        "responses": total,
    }


def classroom_origin():
    try:
        probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        probe.connect(("8.8.8.8", 80))
        address = probe.getsockname()[0]
        probe.close()
    except OSError:
        address = "127.0.0.1"
    if not address or address.startswith("127."):
        address = "127.0.0.1"
    return f"http://{address}:5173"


class InteractiveJoinOriginView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request):
        return Response({"origin": classroom_origin()})


class InteractiveListCreateView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request):
        quizzes = quiz_queryset(request.user)
        return Response({"quizzes": [serialize_quiz(quiz) for quiz in quizzes]})

    @transaction.atomic
    def post(self, request):
        serializer = InteractiveQuizWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        join_code = new_join_code()
        while InteractiveQuiz.objects.filter(join_code=join_code).exists():
            join_code = new_join_code()
        quiz = InteractiveQuiz.objects.create(
            title=data["title"],
            join_code=join_code,
            created_by=request.user,
        )
        save_questions(quiz, data["questions"])
        quiz = quiz_queryset(request.user).get(pk=quiz.pk)
        return Response(
            {"quiz": serialize_quiz(quiz, include_questions=True)},
            status=status.HTTP_201_CREATED,
        )


class InteractiveDetailView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get_object(self, request, quiz_id):
        return quiz_queryset(request.user).filter(pk=quiz_id).first()

    def get(self, request, quiz_id):
        quiz = self.get_object(request, quiz_id)
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"quiz": serialize_quiz(quiz, include_questions=True)})

    @transaction.atomic
    def put(self, request, quiz_id):
        quiz = self.get_object(request, quiz_id)
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        if quiz.status == InteractiveQuiz.Status.LIVE:
            return Response(
                {"detail": "Close the live quiz before editing its questions."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = InteractiveQuizWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        quiz.title = data["title"]
        quiz.save(update_fields=["title", "updated_at"])
        save_questions(quiz, data["questions"])
        quiz = quiz_queryset(request.user).get(pk=quiz.pk)
        return Response({"quiz": serialize_quiz(quiz, include_questions=True)})

    def delete(self, request, quiz_id):
        quiz = self.get_object(request, quiz_id)
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        quiz.delete()
        return Response({"detail": "Interactive quiz deleted."})


class InteractiveLiveView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        if not quiz.questions.exists():
            return Response(
                {"detail": "Add a question before starting the quiz."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        quiz.status = InteractiveQuiz.Status.LIVE
        quiz.answer_revealed = False
        quiz.current_index = 0
        quiz.save(update_fields=["status", "answer_revealed", "current_index", "updated_at"])
        quiz.questions.update(answer_revealed=False)
        return Response({"quiz": serialize_quiz(quiz, include_questions=True)})


class InteractiveCloseView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        quiz.status = InteractiveQuiz.Status.CLOSED
        quiz.save(update_fields=["status", "updated_at"])
        return Response({"quiz": serialize_quiz(quiz)})


class InteractiveQuestionView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            index = int(request.data.get("current_index"))
        except (TypeError, ValueError):
            return Response({"detail": "Choose a question."}, status=status.HTTP_400_BAD_REQUEST)
        last = quiz.questions.count() - 1
        if index < 0 or index > last:
            return Response({"detail": "Choose a question."}, status=status.HTTP_400_BAD_REQUEST)
        quiz.current_index = index
        quiz.save(update_fields=["current_index", "updated_at"])
        return Response({"quiz": serialize_quiz(quiz, include_questions=True)})


class InteractiveRevealView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        try:
            question_id = int(request.data.get("question_id"))
        except (TypeError, ValueError):
            question = current_question(quiz)
        else:
            question = quiz.questions.filter(pk=question_id).first()
        if question is None or not question.answer_view:
            return Response(
                {"detail": "This question has no answer or view to show."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        question.answer_revealed = bool(request.data.get("revealed", True))
        question.save(update_fields=["answer_revealed"])
        quiz.answer_revealed = question.answer_revealed
        quiz.save(update_fields=["answer_revealed", "updated_at"])
        return Response({"quiz": serialize_quiz(quiz), "question": question_results(question)})


class InteractiveResultsView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        index = parse_index(request.query_params.get("index"), quiz.current_index)
        question = question_at(quiz, index) or current_question(quiz)
        payload = serialize_quiz(quiz)
        if question is not None:
            payload["current_index"] = quiz_questions(quiz).index(question)
        return Response(
            {
                "quiz": payload,
                "question": question_results(question) if question else None,
            }
        )


class InteractiveQrView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Interactive quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        origin = (request.query_params.get("origin") or "").rstrip("/")
        if not origin.startswith(("http://", "https://")):
            return Response({"detail": "A join address is required."}, status=status.HTTP_400_BAD_REQUEST)
        url = f"{origin}/join/{quiz.join_code}"
        image = qrcode.make(url, image_factory=qrcode.image.svg.SvgImage, border=2)
        buffer = io.BytesIO()
        image.save(buffer)
        return HttpResponse(buffer.getvalue(), content_type="image/svg+xml")


def public_quiz(code):
    return (
        InteractiveQuiz.objects.filter(join_code__iexact=code.strip())
        .prefetch_related("questions__options")
        .first()
    )


class InteractiveJoinView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, code):
        quiz = public_quiz(code)
        if quiz is None:
            return Response({"detail": "This interactive quiz was not found."}, status=status.HTTP_404_NOT_FOUND)
        questions = quiz_questions(quiz)
        index = parse_index(request.query_params.get("question_index"), 0)
        if questions:
            index = min(max(index, 0), len(questions) - 1)
        else:
            index = 0
        question = questions[index] if quiz.status == InteractiveQuiz.Status.LIVE and questions else None
        participant_key = request.query_params.get("participant_key", "")
        selected_option_id = None
        if question and participant_key:
            response = question.responses.filter(participant_key=participant_key).first()
            if response:
                selected_option_id = response.option_id
        results = question_results(question) if question else None
        return Response(
            {
                "title": quiz.title,
                "status": quiz.status,
                "question_index": index,
                "question_count": len(questions),
                "selected_option_id": selected_option_id,
                "results": results,
                "question": (
                    {
                        "id": question.id,
                        "order": question.order,
                        "question_text": question.question_text,
                        "answer_view": question.answer_view if question.answer_revealed else "",
                        "options": [
                            {
                                "id": option.id,
                                "label": option.label,
                                "option_text": option.option_text,
                            }
                            for option in question.options.all()
                        ],
                    }
                    if question
                    else None
                ),
            }
        )


class InteractiveAnswerView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request, code):
        quiz = public_quiz(code)
        if quiz is None:
            return Response({"detail": "This interactive quiz was not found."}, status=status.HTTP_404_NOT_FOUND)
        if quiz.status != InteractiveQuiz.Status.LIVE:
            return Response(
                {"detail": "This interactive quiz is not open for answers."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        participant_key = str(request.data.get("participant_key") or "").strip()
        if len(participant_key) < 8 or len(participant_key) > 64:
            return Response({"detail": "Open the quiz again from this device."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            question_id = int(request.data.get("question_id"))
            option_id = int(request.data.get("option_id"))
        except (TypeError, ValueError):
            return Response({"detail": "Choose an option."}, status=status.HTTP_400_BAD_REQUEST)
        question = quiz.questions.filter(pk=question_id).first()
        if question is None:
            return Response({"detail": "Choose a question."}, status=status.HTTP_400_BAD_REQUEST)
        option = question.options.filter(pk=option_id).first()
        if option is None:
            return Response({"detail": "Choose an option."}, status=status.HTTP_400_BAD_REQUEST)
        InteractiveResponse.objects.update_or_create(
            question=question,
            participant_key=participant_key,
            defaults={"option": option},
        )
        return Response(
            {
                "detail": "Answer recorded.",
                "selected_option_id": option.id,
                "results": question_results(question),
            }
        )
