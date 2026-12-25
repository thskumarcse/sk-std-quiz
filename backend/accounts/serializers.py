from datetime import datetime

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from accounts.models import Department, Program, School, Semester, User


def exclude_instance(queryset, instance):
    if instance is not None:
        return queryset.exclude(pk=instance.pk)
    return queryset


def parse_dob(value):
    if hasattr(value, "year"):
        return value
    text = str(value).strip()
    for fmt in ("%d-%m-%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise serializers.ValidationError("Enter date of birth as DD-MM-YYYY.")


class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = ["id", "name", "code"]


class DepartmentSerializer(serializers.ModelSerializer):
    school = SchoolSerializer(read_only=True)

    class Meta:
        model = Department
        fields = ["id", "name", "code", "school"]


class SemesterSerializer(serializers.ModelSerializer):
    class Meta:
        model = Semester
        fields = ["id", "number", "program"]


class ProgramSerializer(serializers.ModelSerializer):
    department = DepartmentSerializer(read_only=True)
    semesters = SemesterSerializer(many=True, read_only=True)

    class Meta:
        model = Program
        fields = ["id", "name", "code", "department", "duration_semesters", "semesters"]


class UserSerializer(serializers.ModelSerializer):
    profile = serializers.SerializerMethodField()
    date_of_birth = serializers.DateField(format="%d-%m-%Y", allow_null=True)

    class Meta:
        model = User
        fields = [
            "id",
            "username",
            "full_name",
            "role",
            "email",
            "date_of_birth",
            "is_activated",
            "profile",
        ]

    def get_profile(self, user):
        if user.role == User.Role.STUDENT and hasattr(user, "student_profile"):
            profile = user.student_profile
            return {
                "roll_no": profile.roll_no,
                "semester": profile.semester.number,
                "semester_id": profile.semester_id,
                "program": ProgramSerializer(profile.program).data,
                "department": DepartmentSerializer(profile.program.department).data,
                "school": SchoolSerializer(profile.program.department.school).data,
            }
        if user.role == User.Role.FACULTY and hasattr(user, "faculty_profile"):
            profile = user.faculty_profile
            return {
                "emp_id": profile.emp_id,
                "department": DepartmentSerializer(profile.department).data,
                "school": SchoolSerializer(profile.department.school).data,
            }
        return None


class IdentifySerializer(serializers.Serializer):
    login_id = serializers.CharField(max_length=50)


class VerifyDobSerializer(serializers.Serializer):
    login_id = serializers.CharField(max_length=50)
    date_of_birth = serializers.CharField()

    def validate_date_of_birth(self, value):
        return parse_dob(value)


class SetPasswordSerializer(serializers.Serializer):
    activation_token = serializers.CharField()
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": "Passwords do not match."}
            )
        validate_password(attrs["password"])
        return attrs


class LoginSerializer(serializers.Serializer):
    login_id = serializers.CharField(max_length=50)
    password = serializers.CharField(write_only=True)


class RegisterSerializer(serializers.Serializer):
    role = serializers.ChoiceField(choices=["student", "faculty"])
    login_id = serializers.CharField(max_length=50)
    full_name = serializers.CharField(max_length=150)
    date_of_birth = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    school_id = serializers.IntegerField()
    department_id = serializers.IntegerField()
    program_id = serializers.IntegerField(required=False, allow_null=True)
    semester_id = serializers.IntegerField(required=False, allow_null=True)
    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    def validate_login_id(self, value):
        login_id = value.strip()
        if not login_id:
            raise serializers.ValidationError("Enter the roll number or employee ID.")
        if User.objects.filter(username__iexact=login_id).exists():
            raise serializers.ValidationError("This ID is already registered.")
        return login_id

    def validate_full_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Enter the full name.")
        return name

    def validate_date_of_birth(self, value):
        if value in (None, ""):
            return None
        return parse_dob(value)

    def validate(self, attrs):
        if attrs["password"] != attrs["confirm_password"]:
            raise serializers.ValidationError({"confirm_password": "Passwords do not match."})
        validate_password(attrs["password"])
        department = Department.objects.select_related("school").filter(pk=attrs["department_id"]).first()
        if department is None:
            raise serializers.ValidationError({"department_id": "Department not found."})
        if department.school_id != attrs["school_id"]:
            raise serializers.ValidationError({"department_id": "Select a department in the chosen school."})
        attrs["department"] = department
        if attrs["role"] == "student":
            program = Program.objects.filter(pk=attrs.get("program_id"), department=department).first()
            if program is None:
                raise serializers.ValidationError({"program_id": "Select a program in the chosen department."})
            semester = Semester.objects.filter(pk=attrs.get("semester_id"), program=program).first()
            if semester is None:
                raise serializers.ValidationError(
                    {"semester_id": "Select a semester that belongs to the chosen program."}
                )
            attrs["program"] = program
            attrs["semester"] = semester
        return attrs


class CreateSchoolSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=150)
    code = serializers.CharField(max_length=20)

    def validate_code(self, value):
        code = value.strip().upper()
        if exclude_instance(
            School.objects.filter(code__iexact=code), self.context.get("instance")
        ).exists():
            raise serializers.ValidationError("This school code is already used.")
        return code

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Enter the school name.")
        return name


class CreateDepartmentSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    code = serializers.CharField(max_length=20)
    school_id = serializers.IntegerField(min_value=1)

    def validate_code(self, value):
        code = value.strip().upper()
        if exclude_instance(
            Department.objects.filter(code__iexact=code), self.context.get("instance")
        ).exists():
            raise serializers.ValidationError("This department code is already used.")
        return code

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Enter the department name.")
        return name

    def validate_school_id(self, value):
        if not School.objects.filter(pk=value).exists():
            raise serializers.ValidationError("School not found.")
        return value


class CreateProgramSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=120)
    code = serializers.CharField(max_length=20)
    department_id = serializers.IntegerField()
    duration_semesters = serializers.ChoiceField(choices=[4, 8], default=8)

    def validate_duration_semesters(self, value):
        return int(value)

    def validate_code(self, value):
        code = value.strip().upper()
        if exclude_instance(
            Program.objects.filter(code__iexact=code), self.context.get("instance")
        ).exists():
            raise serializers.ValidationError("This program code is already used.")
        return code

    def validate_name(self, value):
        name = value.strip()
        if not name:
            raise serializers.ValidationError("Enter the program name.")
        return name

    def validate_department_id(self, value):
        if not Department.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Department not found.")
        return value


class CreateSemesterSerializer(serializers.Serializer):
    program_id = serializers.IntegerField(min_value=1)
    number = serializers.IntegerField(min_value=1, max_value=8)

    def validate(self, attrs):
        program = Program.objects.filter(pk=attrs["program_id"]).first()
        if program is None:
            raise serializers.ValidationError({"program_id": "Program not found."})
        if attrs["number"] > program.duration_semesters:
            raise serializers.ValidationError(
                {
                    "number": (
                        f"This program allows Semester 1 to {program.duration_semesters}."
                    )
                }
            )
        existing = Semester.objects.filter(program=program, number=attrs["number"])
        instance = self.context.get("instance")
        if instance is not None:
            existing = existing.exclude(pk=instance.pk)
        if existing.exists():
            raise serializers.ValidationError(
                {"number": "This semester already exists for the selected program."}
            )
        attrs["program"] = program
        return attrs


class CreateStudentSerializer(serializers.Serializer):
    roll_no = serializers.CharField(max_length=50)
    full_name = serializers.CharField(max_length=150)
    date_of_birth = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    program_id = serializers.IntegerField()
    semester_id = serializers.IntegerField()
    email = serializers.EmailField(required=False, allow_blank=True)

    def validate_date_of_birth(self, value):
        if value in (None, ""):
            return None
        return parse_dob(value)

    def validate_roll_no(self, value):
        roll_no = value.strip()
        instance = self.context.get("instance")
        users = User.objects.filter(username__iexact=roll_no)
        if instance is not None:
            users = users.exclude(pk=instance.pk)
        if users.exists():
            raise serializers.ValidationError("This roll number is already registered.")
        return roll_no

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
        return attrs


class CreateFacultySerializer(serializers.Serializer):
    emp_id = serializers.CharField(max_length=50)
    full_name = serializers.CharField(max_length=150)
    date_of_birth = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    department_id = serializers.IntegerField()
    email = serializers.EmailField(required=False, allow_blank=True)

    def validate_date_of_birth(self, value):
        if value in (None, ""):
            return None
        return parse_dob(value)

    def validate_emp_id(self, value):
        emp_id = value.strip()
        instance = self.context.get("instance")
        users = User.objects.filter(username__iexact=emp_id)
        if instance is not None:
            users = users.exclude(pk=instance.pk)
        if users.exists():
            raise serializers.ValidationError("This employee ID is already registered.")
        return emp_id

    def validate_department_id(self, value):
        if not Department.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Department not found.")
        return value
