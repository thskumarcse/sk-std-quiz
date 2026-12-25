from rest_framework import serializers

from accounts.models import Program, Semester, User
from subjects.models import Subject


class SubjectSerializer(serializers.ModelSerializer):
    program_name = serializers.CharField(source="program.name", read_only=True)
    semester_number = serializers.IntegerField(source="semester.number", read_only=True)
    faculty_name = serializers.CharField(source="faculty.full_name", read_only=True)
    faculty_username = serializers.CharField(source="faculty.username", read_only=True)
    question_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Subject
        fields = [
            "id",
            "name",
            "code",
            "program",
            "program_name",
            "semester",
            "semester_number",
            "faculty",
            "faculty_name",
            "faculty_username",
            "question_count",
        ]


class SubjectWriteSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    code = serializers.CharField(max_length=30)
    program_id = serializers.IntegerField()
    semester_id = serializers.IntegerField()
    faculty_id = serializers.IntegerField()

    def validate_code(self, value):
        code = value.strip().upper()
        subjects = Subject.objects.filter(code__iexact=code)
        instance = self.context.get("instance")
        if instance is not None:
            subjects = subjects.exclude(pk=instance.pk)
        if subjects.exists():
            raise serializers.ValidationError("This subject code is already used.")
        return code

    def validate(self, attrs):
        program = Program.objects.filter(pk=attrs["program_id"]).first()
        if program is None:
            raise serializers.ValidationError({"program_id": "Program not found."})
        semester = Semester.objects.filter(
            pk=attrs["semester_id"], program=program
        ).first()
        if semester is None:
            raise serializers.ValidationError(
                {"semester_id": "Select a semester that belongs to the chosen program."}
            )
        attrs["program"] = program
        attrs["semester"] = semester
        faculty = User.objects.filter(
            pk=attrs["faculty_id"], role__in=[User.Role.FACULTY, User.Role.ADMIN]
        ).select_related("faculty_profile__department").first()
        if faculty is None:
            raise serializers.ValidationError(
                {"faculty_id": "Select a registered faculty member."}
            )
        if faculty.role == User.Role.FACULTY:
            faculty_department = getattr(getattr(faculty, "faculty_profile", None), "department", None)
            program_code = program.department.code.upper()
            faculty_code = faculty_department.code.upper() if faculty_department else ""
            associated = {"CSE", "IT"}
            if program_code in associated:
                if faculty_code not in associated:
                    raise serializers.ValidationError(
                        {"faculty_id": "CSE and IT faculty can teach CSE and IT programs."}
                    )
            elif faculty_department and faculty_department.id != program.department_id:
                raise serializers.ValidationError(
                    {"faculty_id": "Select a faculty member from this program's department."}
                )
        attrs["faculty"] = faculty
        return attrs
