from datetime import timedelta

from django.db import transaction
from django.db.models import Prefetch
from django.http import HttpResponse
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import Department, Program, Semester, User
from accounts.permissions import IsAdminOrFacultyRole
from questions.models import Question
from quizzes.models import (
    Quiz,
    QuizClassAssignment,
    QuizQuestion,
    QuizStudentAssignment,
)
from quizzes.exports import PERIODS, REPORTS, semester_excel, semester_pdf, semester_rows
from quizzes.results import serialize_creator_results
from quizzes.serializers import QuizWriteSerializer, serialize_quiz
from students.models import StudentProfile
from subjects.models import Subject


def quiz_queryset(user):
    queryset = Quiz.objects.select_related(
        "subject__program__department",
        "subject__semester",
        "subject__faculty",
        "created_by",
    ).prefetch_related(
        Prefetch("quiz_questions", queryset=QuizQuestion.objects.order_by("order", "id")),
        Prefetch(
            "class_assignments",
            queryset=QuizClassAssignment.objects.select_related("program", "semester"),
        ),
        "student_assignments",
    )
    if user.role == User.Role.ADMIN:
        return queryset
    return queryset.filter(created_by=user)


def available_subjects(user):
    queryset = Subject.objects.select_related("program", "semester")
    if user.role == User.Role.ADMIN:
        return queryset
    return queryset.filter(faculty=user)


def teaching_department_codes(user):
    if user.role == User.Role.ADMIN:
        return None
    profile = getattr(user, "faculty_profile", None)
    code = ""
    if profile is not None and profile.department_id:
        code = profile.department.code.upper()
    if code in {"CSE", "IT"}:
        return {"CSE", "IT"}
    return {code} if code else set()


def programs_for_user(user):
    queryset = Program.objects.select_related("department")
    codes = teaching_department_codes(user)
    if codes is None:
        return queryset
    return queryset.filter(department__code__in=codes)


def departments_for_user(user):
    queryset = Department.objects.all()
    codes = teaching_department_codes(user)
    if codes is None:
        return queryset
    return queryset.filter(code__in=codes)


def save_quiz_contents(quiz, data):
    quiz.quiz_questions.all().delete()
    QuizQuestion.objects.bulk_create(
        [
            QuizQuestion(
                quiz=quiz,
                question=question,
                order=index,
                marks=question.marks,
            )
            for index, question in enumerate(data["questions"], start=1)
        ]
    )
    quiz.class_assignments.all().delete()
    QuizClassAssignment.objects.bulk_create(
        [
            QuizClassAssignment(
                quiz=quiz,
                program=item["program"],
                semester=item["semester"],
            )
            for item in data["resolved_classes"]
        ]
    )
    quiz.student_assignments.all().delete()
    QuizStudentAssignment.objects.bulk_create(
        [
            QuizStudentAssignment(quiz=quiz, student=student)
            for student in data["students"]
        ]
    )


class QuizOptionsView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request):
        subjects = [
            {
                "id": subject.id,
                "code": subject.code,
                "name": subject.name,
                "program_id": subject.program_id,
                "program_code": subject.program.code,
                "semester_id": subject.semester_id,
                "semester_number": subject.semester.number,
            }
            for subject in available_subjects(request.user)
        ]
        programs = [
            {
                "id": program.id,
                "code": program.code,
                "name": program.name,
                "department_id": program.department_id,
                "department_code": program.department.code,
            }
            for program in programs_for_user(request.user)
        ]
        departments = [
            {"id": department.id, "code": department.code, "name": department.name}
            for department in departments_for_user(request.user)
        ]
        program_ids = [program["id"] for program in programs]
        semesters = list(
            Semester.objects.filter(program_id__in=program_ids).values("id", "program_id", "number")
        )
        students = [
            {
                "id": student.id,
                "roll_no": student.roll_no,
                "full_name": student.user.full_name,
                "program_id": student.program_id,
                "semester_id": student.semester_id,
            }
            for student in StudentProfile.objects.select_related("user")
        ]
        questions = []
        subject_id = request.query_params.get("subject")
        if subject_id:
            subject = available_subjects(request.user).filter(pk=subject_id).first()
            if subject is None:
                return Response(
                    {"detail": "Subject not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            questions = [
                {
                    "id": question.id,
                    "question_text": question.question_text,
                    "difficulty": question.difficulty,
                    "marks": question.marks,
                }
                for question in Question.objects.filter(subject=subject)
            ]
        return Response(
            {
                "subjects": subjects,
                "departments": departments,
                "programs": programs,
                "semesters": semesters,
                "students": students,
                "questions": questions,
            }
        )


class QuizListCreateView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request):
        quizzes = quiz_queryset(request.user)
        return Response({"quizzes": [serialize_quiz(quiz) for quiz in quizzes]})

    @transaction.atomic
    def post(self, request):
        serializer = QuizWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        quiz = Quiz.objects.create(
            title=data["title"],
            subject=data["subject"],
            created_by=request.user,
            instructions=data.get("instructions", ""),
            duration_minutes=data["duration_minutes"],
            start_mode=data["start_mode"],
            starts_at=data.get("starts_at"),
            ends_at=data.get("ends_at"),
            status=data["status"],
            shuffle_questions=data.get("shuffle_questions", True),
        )
        save_quiz_contents(quiz, data)
        quiz = quiz_queryset(request.user).get(pk=quiz.pk)
        return Response(
            {"quiz": serialize_quiz(quiz, include_details=True)},
            status=status.HTTP_201_CREATED,
        )


class QuizDetailView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get_object(self, request, quiz_id):
        return quiz_queryset(request.user).filter(pk=quiz_id).first()

    def get(self, request, quiz_id):
        quiz = self.get_object(request, quiz_id)
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response({"quiz": serialize_quiz(quiz, include_details=True)})

    @transaction.atomic
    def put(self, request, quiz_id):
        quiz = self.get_object(request, quiz_id)
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        serializer = QuizWriteSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        quiz.title = data["title"]
        quiz.subject = data["subject"]
        quiz.instructions = data.get("instructions", "")
        quiz.duration_minutes = data["duration_minutes"]
        quiz.start_mode = data["start_mode"]
        if quiz.start_mode == Quiz.StartMode.MANUAL and quiz.started_at:
            quiz.ends_at = quiz.started_at + timedelta(minutes=quiz.duration_minutes)
        else:
            quiz.starts_at = data.get("starts_at")
            quiz.ends_at = data.get("ends_at")
            if quiz.start_mode == Quiz.StartMode.MANUAL:
                quiz.starts_at = None
                quiz.ends_at = None
                quiz.started_at = None
        quiz.status = data["status"]
        quiz.shuffle_questions = data.get("shuffle_questions", True)
        quiz.save()
        save_quiz_contents(quiz, data)
        quiz = quiz_queryset(request.user).get(pk=quiz.pk)
        return Response({"quiz": serialize_quiz(quiz, include_details=True)})

    def delete(self, request, quiz_id):
        quiz = self.get_object(request, quiz_id)
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        quiz.delete()
        return Response({"detail": "Quiz deleted."})


class QuizReuseView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    @transaction.atomic
    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        starts_at = None
        ends_at = None
        if quiz.start_mode == Quiz.StartMode.SCHEDULED:
            starts_at = timezone.now() + timedelta(days=1)
            ends_at = starts_at + timedelta(minutes=quiz.duration_minutes)
        copy = Quiz.objects.create(
            title=quiz.title,
            subject=quiz.subject,
            created_by=request.user,
            instructions=quiz.instructions,
            duration_minutes=quiz.duration_minutes,
            start_mode=quiz.start_mode,
            starts_at=starts_at,
            ends_at=ends_at,
            status=Quiz.Status.DRAFT,
            shuffle_questions=quiz.shuffle_questions,
        )
        QuizQuestion.objects.bulk_create(
            [
                QuizQuestion(
                    quiz=copy,
                    question=item.question,
                    order=item.order,
                    marks=item.marks,
                )
                for item in quiz.quiz_questions.all()
            ]
        )
        copy = quiz_queryset(request.user).get(pk=copy.pk)
        return Response(
            {"quiz": serialize_quiz(copy, include_details=True)},
            status=status.HTTP_201_CREATED,
        )


class QuizPublishResultsView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        if quiz.status == Quiz.Status.DRAFT:
            return Response(
                {"detail": "Publish the quiz before releasing results."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        quiz.results_published = True
        quiz.results_published_at = timezone.now()
        quiz.save(update_fields=["results_published", "results_published_at", "updated_at"])
        return Response({"quiz": serialize_quiz(quiz)})


class QuizStartView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        if quiz.status != Quiz.Status.PUBLISHED:
            return Response(
                {"detail": "Publish the quiz before starting it."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quiz.start_mode != Quiz.StartMode.MANUAL:
            return Response(
                {"detail": "This quiz starts automatically at the scheduled time."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quiz.started_at:
            return Response(
                {"detail": "This quiz has already been started."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        now = timezone.now()
        quiz.started_at = now
        quiz.starts_at = now
        quiz.ends_at = now + timedelta(minutes=quiz.duration_minutes)
        quiz.save(update_fields=["started_at", "starts_at", "ends_at", "updated_at"])
        return Response({"quiz": serialize_quiz(quiz)})


class QuizCloseView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def post(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        quiz.status = Quiz.Status.CLOSED
        quiz.ends_at = timezone.now()
        quiz.save(update_fields=["status", "ends_at", "updated_at"])
        return Response({"quiz": serialize_quiz(quiz)})


class QuizResultsView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request, quiz_id):
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        results = serialize_creator_results(quiz)
        submitted = [row for row in results if row["status"] == "submitted"]
        return Response(
            {
                "quiz": serialize_quiz(quiz),
                "results": results,
                "summary": {
                    "assigned_count": len(results),
                    "submitted_count": len(submitted),
                    "average_percentage": (
                        round(sum(row["percentage"] or 0 for row in submitted) / len(submitted), 2)
                        if submitted
                        else None
                    ),
                },
            }
        )


def semester_request(request):
    try:
        year = int(request.query_params.get("year", ""))
    except (TypeError, ValueError):
        return None, None, Response(
            {"detail": "Choose a year for the semester report."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    period = request.query_params.get("period", "")
    if period not in PERIODS or year < 2000 or year > 2100:
        return None, None, Response(
            {"detail": "Choose January–June or July–December and a valid year."},
            status=status.HTTP_400_BAD_REQUEST,
        )
    return year, period, None


class SemesterReportView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request, file_format=None):
        year, period, error = semester_request(request)
        if error:
            return error
        try:
            department_id = int(request.query_params.get("department_id", ""))
        except (TypeError, ValueError):
            return Response(
                {"detail": "Choose a department for the semester report."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        department = departments_for_user(request.user).filter(pk=department_id).first()
        if department is None:
            return Response(
                {"detail": "Choose a department for the semester report."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        quizzes = quiz_queryset(request.user).prefetch_related(
            "class_assignments__program",
            "class_assignments__semester",
            "student_assignments",
        )
        rows = [
            row
            for row in semester_rows(quizzes, year, period)
            if row["department_id"] == department.id
        ]
        if file_format is None:
            return Response(
                {
                    "year": year,
                    "period": period,
                    "department_id": department.id,
                    "rows": [
                        {
                            "quiz_name": row["quiz_name"],
                            "batch": row["batch"],
                            "date": row["date"],
                        }
                        for row in rows
                    ],
                }
            )
        if file_format not in {"pdf", "excel"}:
            return Response({"detail": "Report not found."}, status=status.HTTP_404_NOT_FOUND)
        if file_format == "pdf":
            content = semester_pdf(request.user, rows, year, period, department)
            response = HttpResponse(content, content_type="application/pdf")
            extension = "pdf"
        else:
            content = semester_excel(request.user, rows, year, period, department)
            response = HttpResponse(
                content,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            extension = "xlsx"
        response["Content-Disposition"] = (
            f'attachment; filename="semester_report_{year}_{period}.{extension}"'
        )
        return response


class QuizReportView(APIView):
    permission_classes = [IsAdminOrFacultyRole]

    def get(self, request, quiz_id, report_name, file_format):
        report = REPORTS.get(report_name)
        if report is None or file_format not in {"pdf", "excel"}:
            return Response({"detail": "Report not found."}, status=status.HTTP_404_NOT_FOUND)
        quiz = quiz_queryset(request.user).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)
        pdf_builder, excel_builder, filename = report
        students = serialize_creator_results(quiz)
        if report_name == "questions":
            content = pdf_builder(quiz) if file_format == "pdf" else excel_builder(quiz)
        else:
            content = pdf_builder(quiz, students) if file_format == "pdf" else excel_builder(quiz, students)
        if file_format == "pdf":
            response = HttpResponse(content, content_type="application/pdf")
            extension = "pdf"
        else:
            response = HttpResponse(
                content,
                content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
            extension = "xlsx"
        response["Content-Disposition"] = f'attachment; filename="{filename}.{extension}"'
        return response

