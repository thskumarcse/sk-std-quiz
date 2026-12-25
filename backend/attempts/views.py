import random
from datetime import timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.permissions import IsStudentRole
from attempts.models import Attempt, AttemptAnswer, AttemptQuestion
from questions.models import Option
from quizzes.models import Quiz
from quizzes.student import assigned_quizzes, serialize_student_quiz


def student_profile(user):
    return getattr(user, "student_profile", None)


def evaluate_attempt(attempt):
    answers = {
        answer.question_id: answer
        for answer in attempt.answers.all()
    }
    score = 0
    max_score = 0
    for item in attempt.attempt_questions.select_related("question"):
        max_score += item.marks
        answer = answers.get(item.question_id)
        selected = answer.selected_label if answer else ""
        correct = Option.objects.filter(
            question_id=item.question_id, is_correct=True
        ).first()
        is_correct = bool(correct and selected == correct.label)
        marks_awarded = item.marks if is_correct else 0
        score += marks_awarded
        AttemptAnswer.objects.update_or_create(
            attempt=attempt,
            question_id=item.question_id,
            defaults={
                "selected_label": selected,
                "is_correct": is_correct,
                "marks_awarded": marks_awarded,
            },
        )
    attempt.score = score
    attempt.max_score = max_score
    attempt.status = Attempt.Status.SUBMITTED
    attempt.submitted_at = timezone.now()
    attempt.save(update_fields=["score", "max_score", "status", "submitted_at"])
    return attempt


def close_if_expired(attempt):
    if (
        attempt.status == Attempt.Status.IN_PROGRESS
        and timezone.now() > attempt.deadline_at
    ):
        evaluate_attempt(attempt)
    return attempt


def serialize_attempt(attempt, include_paper=True):
    payload = {
        "id": attempt.id,
        "quiz_id": attempt.quiz_id,
        "quiz_title": attempt.quiz.title,
        "subject_code": attempt.quiz.subject.code,
        "instructions": attempt.quiz.instructions,
        "status": attempt.status,
        "started_at": attempt.started_at.isoformat(),
        "deadline_at": attempt.deadline_at.isoformat(),
        "submitted_at": attempt.submitted_at.isoformat() if attempt.submitted_at else None,
        "duration_minutes": attempt.quiz.duration_minutes,
    }
    if include_paper:
        answers = {
            answer.question_id: answer.selected_label
            for answer in attempt.answers.all()
        }
        payload["questions"] = [
            {
                "id": item.question_id,
                "order": item.order,
                "marks": item.marks,
                "question_text": item.question.question_text,
                "options": [
                    {"label": option.label, "option_text": option.option_text}
                    for option in item.question.options.all()
                ],
                "selected_label": answers.get(item.question_id, ""),
            }
            for item in attempt.attempt_questions.select_related("question").prefetch_related(
                "question__options"
            )
        ]
    return payload


class StudentQuizListView(APIView):
    permission_classes = [IsStudentRole]

    def get(self, request):
        student = student_profile(request.user)
        if student is None:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        now = timezone.now()
        attempts = {
            attempt.quiz_id: attempt
            for attempt in Attempt.objects.filter(student=student)
        }
        quizzes = []
        for quiz in assigned_quizzes(student):
            attempt = attempts.get(quiz.id)
            if attempt:
                close_if_expired(attempt)
            quizzes.append(serialize_student_quiz(quiz, attempt, now))
        return Response({"quizzes": quizzes})


class StudentQuizStartView(APIView):
    permission_classes = [IsStudentRole]

    @transaction.atomic
    def post(self, request, quiz_id):
        student = student_profile(request.user)
        if student is None:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        quiz = assigned_quizzes(student).filter(pk=quiz_id).first()
        if quiz is None:
            return Response({"detail": "Quiz not found."}, status=status.HTTP_404_NOT_FOUND)

        now = timezone.now()
        attempt = Attempt.objects.filter(quiz=quiz, student=student).first()
        if attempt:
            close_if_expired(attempt)
            if attempt.status == Attempt.Status.SUBMITTED:
                return Response(
                    {"detail": "You have already submitted this quiz."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            return Response({"attempt": serialize_attempt(attempt)})

        if quiz.status != Quiz.Status.PUBLISHED:
            return Response(
                {"detail": "This quiz is closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quiz.start_mode == Quiz.StartMode.MANUAL and not quiz.started_at:
            return Response(
                {"detail": "This quiz has not been started by the faculty yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quiz.starts_at and now < quiz.starts_at:
            return Response(
                {"detail": "This quiz has not started yet."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if quiz.ends_at and now > quiz.ends_at:
            return Response(
                {"detail": "This quiz is closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        duration_deadline = now + timedelta(minutes=quiz.duration_minutes)
        deadline = min(quiz.ends_at, duration_deadline) if quiz.ends_at else duration_deadline
        attempt = Attempt.objects.create(
            quiz=quiz,
            student=student,
            started_at=now,
            deadline_at=deadline,
            max_score=sum(item.marks for item in quiz.quiz_questions.all()),
        )
        quiz_questions = list(quiz.quiz_questions.select_related("question"))
        if quiz.shuffle_questions:
            random.shuffle(quiz_questions)
        AttemptQuestion.objects.bulk_create(
            [
                AttemptQuestion(
                    attempt=attempt,
                    question=item.question,
                    order=index,
                    marks=item.marks,
                )
                for index, item in enumerate(quiz_questions, start=1)
            ]
        )
        attempt = Attempt.objects.select_related("quiz__subject").get(pk=attempt.pk)
        return Response(
            {"attempt": serialize_attempt(attempt)},
            status=status.HTTP_201_CREATED,
        )


class StudentAttemptDetailView(APIView):
    permission_classes = [IsStudentRole]

    def get_object(self, request, attempt_id):
        student = student_profile(request.user)
        if student is None:
            return None
        return (
            Attempt.objects.select_related("quiz__subject")
            .filter(pk=attempt_id, student=student)
            .first()
        )

    def get(self, request, attempt_id):
        attempt = self.get_object(request, attempt_id)
        if attempt is None:
            return Response({"detail": "Attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        close_if_expired(attempt)
        return Response({"attempt": serialize_attempt(attempt)})


class StudentAttemptAnswerView(APIView):
    permission_classes = [IsStudentRole]

    @transaction.atomic
    def post(self, request, attempt_id):
        student = student_profile(request.user)
        attempt = (
            Attempt.objects.select_related("quiz")
            .filter(pk=attempt_id, student=student)
            .first()
            if student
            else None
        )
        if attempt is None:
            return Response({"detail": "Attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        close_if_expired(attempt)
        if attempt.status != Attempt.Status.IN_PROGRESS:
            return Response(
                {"detail": "This quiz is no longer open for answers."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        question_id = request.data.get("question_id")
        selected_label = str(request.data.get("selected_label") or "").strip().upper()
        if selected_label not in {"A", "B", "C", "D"}:
            return Response(
                {"detail": "Choose option A, B, C, or D."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not attempt.attempt_questions.filter(question_id=question_id).exists():
            return Response(
                {"detail": "Question not found in this quiz."},
                status=status.HTTP_404_NOT_FOUND,
            )
        AttemptAnswer.objects.update_or_create(
            attempt=attempt,
            question_id=question_id,
            defaults={"selected_label": selected_label},
        )
        return Response({"detail": "Answer saved."})


class StudentAttemptSubmitView(APIView):
    permission_classes = [IsStudentRole]

    @transaction.atomic
    def post(self, request, attempt_id):
        student = student_profile(request.user)
        attempt = (
            Attempt.objects.select_related("quiz__subject")
            .filter(pk=attempt_id, student=student)
            .first()
            if student
            else None
        )
        if attempt is None:
            return Response({"detail": "Attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        if attempt.status == Attempt.Status.SUBMITTED:
            return Response({"attempt": serialize_attempt(attempt, include_paper=False)})
        evaluate_attempt(attempt)
        return Response({"attempt": serialize_attempt(attempt, include_paper=False)})


def serialize_result(attempt):
    answers = {answer.question_id: answer for answer in attempt.answers.all()}
    percentage = round((attempt.score / attempt.max_score) * 100, 2) if attempt.max_score else 0
    review = []
    for item in attempt.attempt_questions.select_related("question").prefetch_related("question__options"):
        answer = answers.get(item.question_id)
        correct = next((option.label for option in item.question.options.all() if option.is_correct), "")
        review.append(
            {
                "id": item.question_id,
                "order": item.order,
                "marks": item.marks,
                "question_text": item.question.question_text,
                "selected_label": answer.selected_label if answer else "",
                "correct_label": correct,
                "is_correct": bool(answer and answer.is_correct),
                "marks_awarded": answer.marks_awarded if answer else 0,
                "options": [
                    {
                        "label": option.label,
                        "option_text": option.option_text,
                        "is_correct": option.is_correct,
                    }
                    for option in item.question.options.all()
                ],
            }
        )
    return {
        "attempt_id": attempt.id,
        "quiz_id": attempt.quiz_id,
        "quiz_title": attempt.quiz.title,
        "subject_code": attempt.quiz.subject.code,
        "score": attempt.score,
        "max_score": attempt.max_score,
        "percentage": percentage,
        "submitted_at": attempt.submitted_at.isoformat() if attempt.submitted_at else None,
        "review": review,
    }


class StudentResultListView(APIView):
    permission_classes = [IsStudentRole]

    def get(self, request):
        student = student_profile(request.user)
        if student is None:
            return Response(
                {"detail": "Student profile not found."},
                status=status.HTTP_404_NOT_FOUND,
            )
        attempts = (
            Attempt.objects.select_related("quiz__subject")
            .filter(
                student=student,
                status=Attempt.Status.SUBMITTED,
                quiz__results_published=True,
            )
            .order_by("-submitted_at", "-id")
        )
        results = []
        for attempt in attempts:
            percentage = round((attempt.score / attempt.max_score) * 100, 2) if attempt.max_score else 0
            results.append(
                {
                    "attempt_id": attempt.id,
                    "quiz_id": attempt.quiz_id,
                    "quiz_title": attempt.quiz.title,
                    "subject_code": attempt.quiz.subject.code,
                    "score": attempt.score,
                    "max_score": attempt.max_score,
                    "percentage": percentage,
                    "submitted_at": attempt.submitted_at.isoformat() if attempt.submitted_at else None,
                }
            )
        return Response({"results": results})


class StudentResultDetailView(APIView):
    permission_classes = [IsStudentRole]

    def get(self, request, attempt_id):
        student = student_profile(request.user)
        attempt = (
            Attempt.objects.select_related("quiz__subject")
            .filter(pk=attempt_id, student=student)
            .first()
            if student
            else None
        )
        if attempt is None:
            return Response({"detail": "Result not found."}, status=status.HTTP_404_NOT_FOUND)
        close_if_expired(attempt)
        if attempt.status != Attempt.Status.SUBMITTED:
            return Response(
                {"detail": "Submit the quiz before viewing the result."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not attempt.quiz.results_published:
            return Response(
                {"detail": "Results have not been published yet."},
                status=status.HTTP_403_FORBIDDEN,
            )
        return Response({"result": serialize_result(attempt)})

