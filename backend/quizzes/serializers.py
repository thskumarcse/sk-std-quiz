from datetime import timedelta

from rest_framework import serializers

from accounts.models import Program, Semester, User
from questions.models import Question
from quizzes.models import Quiz
from students.models import StudentProfile
from subjects.models import Subject


class ClassAssignmentSerializer(serializers.Serializer):
    program_id = serializers.IntegerField()
    semester_id = serializers.IntegerField()


class QuizWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    subject_id = serializers.IntegerField()
    instructions = serializers.CharField(required=False, allow_blank=True, default="")
    duration_minutes = serializers.IntegerField(min_value=1, max_value=600)
    start_mode = serializers.ChoiceField(
        choices=Quiz.StartMode.choices, default=Quiz.StartMode.SCHEDULED
    )
    starts_at = serializers.DateTimeField(required=False, allow_null=True)
    ends_at = serializers.DateTimeField(required=False, allow_null=True)
    status = serializers.ChoiceField(choices=Quiz.Status.choices, default=Quiz.Status.DRAFT)
    shuffle_questions = serializers.BooleanField(required=False, default=True)
    question_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )
    class_assignments = ClassAssignmentSerializer(many=True, required=False, default=list)
    student_ids = serializers.ListField(
        child=serializers.IntegerField(), required=False, default=list
    )

    def validate_title(self, value):
        title = value.strip()
        if not title:
            raise serializers.ValidationError("Enter a quiz title.")
        return title

    def validate(self, attrs):
        request = self.context["request"]
        subject = Subject.objects.filter(pk=attrs["subject_id"]).first()
        if subject is None:
            raise serializers.ValidationError({"subject_id": "Subject not found."})
        if request.user.role == User.Role.FACULTY and subject.faculty_id != request.user.id:
            raise serializers.ValidationError(
                {"subject_id": "You can create quizzes only for your assigned subjects."}
            )
        attrs["subject"] = subject

        if attrs["start_mode"] == Quiz.StartMode.SCHEDULED:
            if not attrs.get("starts_at"):
                raise serializers.ValidationError(
                    {"starts_at": "Enter the starting time for a scheduled quiz."}
                )
            attrs["ends_at"] = attrs["starts_at"] + timedelta(minutes=attrs["duration_minutes"])
        else:
            attrs["starts_at"] = attrs.get("starts_at")
            attrs["ends_at"] = attrs.get("ends_at")

        question_ids = list(dict.fromkeys(attrs.get("question_ids") or []))
        questions = list(
            Question.objects.filter(id__in=question_ids, subject=subject).order_by("id")
        )
        if len(questions) != len(question_ids):
            raise serializers.ValidationError(
                {"question_ids": "Select questions from the chosen subject."}
            )
        attrs["questions"] = questions
        attrs["question_ids"] = question_ids

        class_assignments = attrs.get("class_assignments") or []
        seen_classes = set()
        resolved_classes = []
        for item in class_assignments:
            key = (item["program_id"], item["semester_id"])
            if key in seen_classes:
                continue
            seen_classes.add(key)
            program = Program.objects.filter(pk=item["program_id"]).first()
            semester = Semester.objects.filter(
                pk=item["semester_id"], program_id=item["program_id"]
            ).first()
            if program is None or semester is None:
                raise serializers.ValidationError(
                    {"class_assignments": "Choose a valid program and semester."}
                )
            resolved_classes.append({"program": program, "semester": semester})
        attrs["resolved_classes"] = resolved_classes

        student_ids = list(dict.fromkeys(attrs.get("student_ids") or []))
        students = list(StudentProfile.objects.filter(id__in=student_ids))
        if len(students) != len(student_ids):
            raise serializers.ValidationError(
                {"student_ids": "One or more selected students were not found."}
            )
        attrs["students"] = students

        if attrs["status"] == Quiz.Status.PUBLISHED:
            if not questions:
                raise serializers.ValidationError(
                    {"question_ids": "Add at least one question before publishing."}
                )
            if not resolved_classes and not students:
                raise serializers.ValidationError(
                    {
                        "class_assignments": "Assign the quiz to a class or to individual students before publishing."
                    }
                )
        return attrs


def serialize_quiz(quiz, include_details=False):
    payload = {
        "id": quiz.id,
        "title": quiz.title,
        "subject_id": quiz.subject_id,
        "subject_code": quiz.subject.code,
        "subject_name": quiz.subject.name,
        "created_by_name": quiz.created_by.full_name,
        "created_by_username": quiz.created_by.username,
        "instructions": quiz.instructions,
        "duration_minutes": quiz.duration_minutes,
        "start_mode": quiz.start_mode,
        "starts_at": quiz.starts_at.isoformat() if quiz.starts_at else None,
        "ends_at": quiz.ends_at.isoformat() if quiz.ends_at else None,
        "started_at": quiz.started_at.isoformat() if quiz.started_at else None,
        "status": quiz.status,
        "shuffle_questions": quiz.shuffle_questions,
        "results_published": quiz.results_published,
        "results_published_at": quiz.results_published_at.isoformat() if quiz.results_published_at else None,
        "question_count": quiz.quiz_questions.count(),
        "total_marks": sum(item.marks for item in quiz.quiz_questions.all()),
        "class_count": quiz.class_assignments.count(),
        "student_count": quiz.student_assignments.count(),
        "classes": [
            f"{item.program.code} Semester {item.semester.number}"
            for item in quiz.class_assignments.select_related("program", "semester")
        ],
        "updated_at": quiz.updated_at.isoformat(),
    }
    if include_details:
        payload["question_ids"] = [item.question_id for item in quiz.quiz_questions.all()]
        payload["class_assignments"] = [
            {
                "program_id": item.program_id,
                "program_code": item.program.code,
                "semester_id": item.semester_id,
                "semester_number": item.semester.number,
            }
            for item in quiz.class_assignments.select_related("program", "semester")
        ]
        payload["student_ids"] = [
            item.student_id for item in quiz.student_assignments.all()
        ]
        payload["students"] = [
            {
                "id": item.student_id,
                "roll_no": item.student.roll_no,
                "full_name": item.student.user.full_name,
            }
            for item in quiz.student_assignments.select_related("student__user")
        ]
    return payload
