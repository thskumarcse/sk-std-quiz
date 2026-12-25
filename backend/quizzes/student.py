from django.db.models import Q
from django.utils import timezone

from attempts.models import Attempt
from quizzes.models import Quiz


def assigned_quizzes(student):
    return (
        Quiz.objects.filter(status__in=[Quiz.Status.PUBLISHED, Quiz.Status.CLOSED])
        .filter(
            Q(class_assignments__program=student.program, class_assignments__semester=student.semester)
            | Q(student_assignments__student=student)
        )
        .select_related("subject")
        .prefetch_related("quiz_questions")
        .distinct()
        .order_by("starts_at", "id")
    )


def quiz_availability(quiz, attempt, now=None):
    now = now or timezone.now()
    if attempt and attempt.status == Attempt.Status.SUBMITTED:
        return "submitted"
    if attempt and attempt.status == Attempt.Status.IN_PROGRESS:
        if now > attempt.deadline_at:
            return "closed"
        return "in_progress"
    if quiz.start_mode == Quiz.StartMode.MANUAL and not quiz.started_at:
        return "waiting"
    if quiz.starts_at and now < quiz.starts_at:
        return "upcoming"
    if quiz.status == Quiz.Status.CLOSED or (quiz.ends_at and now > quiz.ends_at):
        return "closed"
    return "available"


def serialize_student_quiz(quiz, attempt=None, now=None):
    now = now or timezone.now()
    availability = quiz_availability(quiz, attempt, now)
    return {
        "id": quiz.id,
        "title": quiz.title,
        "subject_code": quiz.subject.code,
        "subject_name": quiz.subject.name,
        "instructions": quiz.instructions,
        "duration_minutes": quiz.duration_minutes,
        "start_mode": quiz.start_mode,
        "starts_at": quiz.starts_at.isoformat() if quiz.starts_at else None,
        "ends_at": quiz.ends_at.isoformat() if quiz.ends_at else None,
        "question_count": quiz.quiz_questions.count(),
        "total_marks": sum(item.marks for item in quiz.quiz_questions.all()),
        "availability": availability,
        "attempt_id": attempt.id if attempt else None,
        "attempt_status": attempt.status if attempt else None,
        "results_published": quiz.results_published,
        "score": attempt.score if quiz.results_published and attempt and attempt.status == Attempt.Status.SUBMITTED else None,
        "max_score": attempt.max_score if quiz.results_published and attempt and attempt.status == Attempt.Status.SUBMITTED else None,
        "percentage": (
            round((attempt.score / attempt.max_score) * 100, 2)
            if quiz.results_published and attempt and attempt.status == Attempt.Status.SUBMITTED and attempt.max_score
            else None
        ),
    }
