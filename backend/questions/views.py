from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsAdminOrFacultyRole, IsAdminRole, IsFacultyRole
from questions.bulk import import_questions, template_csv
from questions.models import Option, Question
from questions.serializers import QuestionSerializer, QuestionWriteSerializer


def faculty_questions(user):
    return Question.objects.filter(subject__faculty=user).select_related(
        "subject", "created_by"
    ).prefetch_related("options")


def save_options(question, options, correct_label):
    question.options.all().delete()
    Option.objects.bulk_create(
        [
            Option(
                question=question,
                label=item["label"],
                option_text=item["option_text"],
                is_correct=item["label"] == correct_label,
            )
            for item in options
        ]
    )


class QuestionListCreateView(APIView):
    permission_classes = [IsFacultyRole]

    def get(self, request):
        queryset = filtered_questions(faculty_questions(request.user), request)
        return Response({"questions": QuestionSerializer(queryset, many=True).data})

    @transaction.atomic
    def post(self, request):
        serializer = QuestionWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        question = Question.objects.create(
            subject_id=data["subject_id"],
            created_by=request.user,
            question_text=data["question_text"],
            difficulty=data["difficulty"],
            marks=data["marks"],
        )
        save_options(question, data["options"], data["correct_label"])
        question = faculty_questions(request.user).get(pk=question.pk)
        return Response(
            {"question": QuestionSerializer(question).data},
            status=status.HTTP_201_CREATED,
        )


class QuestionDetailView(APIView):
    permission_classes = [IsFacultyRole]

    def get_object(self, request, question_id):
        return faculty_questions(request.user).filter(pk=question_id).first()

    def get(self, request, question_id):
        question = self.get_object(request, question_id)
        if question is None:
            return Response({"detail": "Question not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"question": QuestionSerializer(question).data})

    @transaction.atomic
    def put(self, request, question_id):
        question = self.get_object(request, question_id)
        if question is None:
            return Response({"detail": "Question not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = QuestionWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        question.subject_id = data["subject_id"]
        question.question_text = data["question_text"]
        question.difficulty = data["difficulty"]
        question.marks = data["marks"]
        question.save()
        save_options(question, data["options"], data["correct_label"])
        question = faculty_questions(request.user).get(pk=question.pk)
        return Response({"question": QuestionSerializer(question).data})

    def delete(self, request, question_id):
        return Response(
            {"detail": "Faculty cannot delete questions. Ask the administrator to delete a question."},
            status=status.HTTP_403_FORBIDDEN,
        )


def admin_questions():
    return Question.objects.select_related("subject", "created_by").prefetch_related(
        "options"
    )


def filtered_questions(queryset, request):
    subject_id = request.query_params.get("subject")
    difficulty = request.query_params.get("difficulty")
    search = request.query_params.get("search", "").strip()
    if subject_id:
        queryset = queryset.filter(subject_id=subject_id)
    if difficulty:
        queryset = queryset.filter(difficulty=difficulty)
    if search:
        queryset = queryset.filter(
            Q(question_text__icontains=search) | Q(subject__code__icontains=search)
        )
    return queryset


class AdminQuestionListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        queryset = filtered_questions(admin_questions(), request)
        return Response({"questions": QuestionSerializer(queryset, many=True).data})

    @transaction.atomic
    def post(self, request):
        serializer = QuestionWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        question = Question.objects.create(
            subject_id=data["subject_id"],
            created_by=request.user,
            question_text=data["question_text"],
            difficulty=data["difficulty"],
            marks=data["marks"],
        )
        save_options(question, data["options"], data["correct_label"])
        question = admin_questions().get(pk=question.pk)
        return Response(
            {"question": QuestionSerializer(question).data},
            status=status.HTTP_201_CREATED,
        )


class AdminQuestionDetailView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request, question_id):
        question = admin_questions().filter(pk=question_id).first()
        if question is None:
            return Response({"detail": "Question not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"question": QuestionSerializer(question).data})

    @transaction.atomic
    def put(self, request, question_id):
        question = admin_questions().filter(pk=question_id).first()
        if question is None:
            return Response({"detail": "Question not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = QuestionWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        question.subject_id = data["subject_id"]
        question.question_text = data["question_text"]
        question.difficulty = data["difficulty"]
        question.marks = data["marks"]
        question.save()
        save_options(question, data["options"], data["correct_label"])
        question = admin_questions().get(pk=question.pk)
        return Response({"question": QuestionSerializer(question).data})

    def delete(self, request, question_id):
        question = Question.objects.filter(pk=question_id).first()
        if question is None:
            return Response({"detail": "Question not found."}, status=status.HTTP_404_NOT_FOUND)
        question.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class QuestionTemplateView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request):
        response = HttpResponse(template_csv(), content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="question_upload_template.csv"'
        return response


class QuestionBulkUploadView(APIView):
    permission_classes = [IsAdminOrFacultyRole]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response(
                {"detail": "Choose a CSV file to upload."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            created = import_questions(uploaded, request.user)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {"created": len(created), "detail": f"{len(created)} question(s) uploaded."},
            status=status.HTTP_201_CREATED,
        )
