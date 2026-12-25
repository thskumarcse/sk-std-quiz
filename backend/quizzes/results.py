from django.db.models import Q

from attempts.models import Attempt
from attempts.views import close_if_expired
from students.models import StudentProfile


def assigned_students_for_quiz(quiz):
    query = Q(pk__in=[])
    for assignment in quiz.class_assignments.all():
        query |= Q(program_id=assignment.program_id, semester_id=assignment.semester_id)
    individual_ids = list(quiz.student_assignments.values_list("student_id", flat=True))
    if individual_ids:
        query |= Q(id__in=individual_ids)
    return (
        StudentProfile.objects.filter(query)
        .select_related("user", "program", "semester")
        .distinct()
        .order_by("roll_no")
    )


def serialize_creator_results(quiz):
    attempts = {
        attempt.student_id: attempt
        for attempt in Attempt.objects.filter(quiz=quiz).select_related("student")
    }
    rows = []
    for student in assigned_students_for_quiz(quiz):
        attempt = attempts.get(student.id)
        if attempt:
            close_if_expired(attempt)
        submitted = bool(attempt and attempt.status == Attempt.Status.SUBMITTED)
        percentage = None
        if submitted and attempt.max_score:
            percentage = round((attempt.score / attempt.max_score) * 100, 2)
        rows.append(
            {
                "student_id": student.id,
                "roll_no": student.roll_no,
                "full_name": student.user.full_name,
                "program_code": student.program.code,
                "semester_number": student.semester.number,
                "status": attempt.status if attempt else "not_attempted",
                "score": attempt.score if submitted else None,
                "max_score": attempt.max_score if submitted else None,
                "percentage": percentage,
                "submitted_at": attempt.submitted_at.isoformat() if submitted and attempt.submitted_at else None,
            }
        )
    return rows
