from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.views import APIView

from accounts.models import (
    ActivationToken,
    Department,
    FacultyProfile,
    Program,
    School,
    Semester,
    User,
)
from accounts.permissions import IsAdminRole
from accounts.student_bulk import import_students, template_csv
from accounts.serializers import (
    CreateDepartmentSerializer,
    CreateFacultySerializer,
    CreateProgramSerializer,
    CreateSchoolSerializer,
    CreateSemesterSerializer,
    CreateStudentSerializer,
    DepartmentSerializer,
    IdentifySerializer,
    LoginSerializer,
    ProgramSerializer,
    SchoolSerializer,
    SemesterSerializer,
    SetPasswordSerializer,
    RegisterSerializer,
    UserSerializer,
    VerifyDobSerializer,
)
from students.models import StudentProfile


class AuthThrottle(AnonRateThrottle):
    scope = "auth"


def find_user(login_id):
    return (
        User.objects.filter(username__iexact=login_id.strip())
        .select_related(
            "student_profile__program__department__school",
            "student_profile__semester",
            "faculty_profile__department__school",
        )
        .first()
    )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class IdentifyView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = IdentifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = find_user(serializer.validated_data["login_id"])
        if user is None or not user.is_active:
            return Response(
                {"detail": "No account found for this ID. Register to create one."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if user.is_activated:
            next_step = "password"
        elif user.date_of_birth:
            next_step = "activate"
        else:
            next_step = "activate_without_dob"
        return Response(
            {
                "login_id": user.username,
                "full_name": user.full_name,
                "role": user.role,
                "next_step": next_step,
                "has_date_of_birth": bool(user.date_of_birth),
            }
        )


class VerifyDobView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = VerifyDobSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = find_user(serializer.validated_data["login_id"])
        dob = serializer.validated_data["date_of_birth"]
        if user is None or not user.is_active:
            return Response(
                {"detail": "No registered account found for this ID."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if not user.date_of_birth:
            return Response(
                {"detail": "This account does not use date of birth. Continue with first-login activation or ask the administrator to reset the password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.date_of_birth != dob:
            return Response(
                {"detail": "Date of birth does not match our records."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token = ActivationToken.issue_for(user)
        return Response(
            {
                "activation_token": token.token,
                "login_id": user.username,
                "full_name": user.full_name,
            }
        )


class BeginActivationView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = IdentifySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = find_user(serializer.validated_data["login_id"])
        if user is None or not user.is_active:
            return Response(
                {"detail": "No registered account found for this ID."},
                status=status.HTTP_404_NOT_FOUND,
            )
        if user.is_activated:
            return Response(
                {"detail": "This account is already activated. Sign in with your password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if user.date_of_birth:
            return Response(
                {"detail": "Confirm date of birth to activate this account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token = ActivationToken.issue_for(user)
        return Response(
            {
                "activation_token": token.token,
                "login_id": user.username,
                "full_name": user.full_name,
            }
        )


class SetPasswordView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = SetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_value = serializer.validated_data["activation_token"]
        activation = (
            ActivationToken.objects.select_related("user")
            .filter(token=token_value)
            .first()
        )
        if activation is None or not activation.is_valid():
            return Response(
                {"detail": "Activation session expired. Start again with your ID and date of birth."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = activation.user
        user.set_password(serializer.validated_data["password"])
        user.is_activated = True
        user.save(update_fields=["password", "is_activated"])
        activation.used_at = timezone.now()
        activation.save(update_fields=["used_at"])
        login(request, user)
        return Response({"user": UserSerializer(user).data})


class RegisterOptionsView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response(
            {
                "schools": SchoolSerializer(School.objects.all(), many=True).data,
                "departments": DepartmentSerializer(
                    Department.objects.select_related("school"), many=True
                ).data,
                "programs": ProgramSerializer(
                    Program.objects.select_related("department__school").prefetch_related(
                        "semesters"
                    ),
                    many=True,
                ).data,
            }
        )


class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    @transaction.atomic
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        role = User.Role.STUDENT if data["role"] == "student" else User.Role.FACULTY
        user = User.objects.create_user(
            username=data["login_id"],
            password=data["password"],
            full_name=data["full_name"],
            role=role,
            date_of_birth=data.get("date_of_birth"),
        )
        if role == User.Role.STUDENT:
            StudentProfile.objects.create(
                user=user,
                roll_no=data["login_id"],
                program=data["program"],
                semester=data["semester"],
            )
        else:
            FacultyProfile.objects.create(
                user=user,
                emp_id=data["login_id"],
                department=data["department"],
            )
        login(request, user)
        return Response({"user": UserSerializer(find_user(user.username)).data}, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        login_id = serializer.validated_data["login_id"]
        password = serializer.validated_data["password"]
        user = find_user(login_id)
        if user is None or not user.is_active:
            return Response(
                {"detail": "Invalid ID or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not user.is_activated:
            return Response(
                {"detail": "This account is not activated yet. Continue with date of birth."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        authenticated = authenticate(
            request, username=user.username, password=password
        )
        if authenticated is None:
            return Response(
                {"detail": "Invalid ID or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        login(request, authenticated)
        return Response({"user": UserSerializer(authenticated).data})


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logout(request)
        return Response({"detail": "Signed out."})


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = find_user(request.user.username)
        return Response({"user": UserSerializer(user).data})


class AdminUserListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        users = User.objects.select_related(
            "student_profile__program__department__school",
            "student_profile__semester",
            "faculty_profile__department__school",
        )
        return Response({"users": UserSerializer(users, many=True).data})


class AdminLookupView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        return Response(
            {
                "schools": SchoolSerializer(School.objects.all(), many=True).data,
                "departments": DepartmentSerializer(
                    Department.objects.select_related("school"), many=True
                ).data,
                "programs": ProgramSerializer(
                    Program.objects.select_related("department__school").prefetch_related(
                        "semesters"
                    ),
                    many=True,
                ).data,
            }
        )


class AdminCreateStudentView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def post(self, request):
        serializer = CreateStudentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.create_user(
            username=data["roll_no"],
            full_name=data["full_name"].strip(),
            role=User.Role.STUDENT,
            date_of_birth=data.get("date_of_birth"),
            email=data.get("email", ""),
        )
        StudentProfile.objects.create(
            user=user,
            roll_no=data["roll_no"],
            program=data["program"],
            semester=data["semester"],
        )
        user = find_user(user.username)
        return Response({"user": UserSerializer(user).data}, status=status.HTTP_201_CREATED)


class AdminStudentTemplateView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        response = HttpResponse(template_csv(), content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="student_upload_template.csv"'
        return response


class AdminStudentBulkUploadView(APIView):
    permission_classes = [IsAdminRole]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        uploaded = request.FILES.get("file")
        if uploaded is None:
            return Response(
                {"detail": "Choose a CSV file to upload."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            created = import_students(uploaded)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(
            {"created": len(created), "detail": f"{len(created)} student(s) uploaded."},
            status=status.HTTP_201_CREATED,
        )


class AdminCreateFacultyView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def post(self, request):
        serializer = CreateFacultySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = User.objects.create_user(
            username=data["emp_id"],
            full_name=data["full_name"].strip(),
            role=User.Role.FACULTY,
            date_of_birth=data.get("date_of_birth"),
            email=data.get("email", ""),
        )
        FacultyProfile.objects.create(
            user=user,
            emp_id=data["emp_id"],
            department_id=data["department_id"],
        )
        user = find_user(user.username)
        return Response({"user": UserSerializer(user).data}, status=status.HTTP_201_CREATED)


class AdminCreateSchoolView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = CreateSchoolSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        school = School.objects.create(
            name=serializer.validated_data["name"],
            code=serializer.validated_data["code"],
        )
        return Response(
            {"school": SchoolSerializer(school).data},
            status=status.HTTP_201_CREATED,
        )


class AdminCreateDepartmentView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = CreateDepartmentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        department = Department.objects.create(
            name=serializer.validated_data["name"],
            code=serializer.validated_data["code"],
            school_id=serializer.validated_data["school_id"],
        )
        department = Department.objects.select_related("school").get(pk=department.pk)
        return Response(
            {"department": DepartmentSerializer(department).data},
            status=status.HTTP_201_CREATED,
        )


class AdminCreateProgramView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def post(self, request):
        serializer = CreateProgramSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        program = Program.objects.create(
            name=data["name"],
            code=data["code"],
            department_id=data["department_id"],
            duration_semesters=data["duration_semesters"],
        )
        program = (
            Program.objects.select_related("department__school")
            .prefetch_related("semesters")
            .get(pk=program.pk)
        )
        return Response(
            {"program": ProgramSerializer(program).data},
            status=status.HTTP_201_CREATED,
        )


class AdminResetActivationView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request, user_id):
        user = User.objects.filter(pk=user_id).first()
        if user is None:
            return Response({"detail": "User not found."}, status=status.HTTP_404_NOT_FOUND)
        if user.role == User.Role.ADMIN:
            return Response(
                {"detail": "Administrator activation cannot be reset here."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.set_unusable_password()
        user.is_activated = False
        user.save(update_fields=["password", "is_activated"])
        ActivationToken.objects.filter(user=user, used_at__isnull=True).update(
            used_at=timezone.now()
        )
        return Response({"user": UserSerializer(find_user(user.username)).data})


def not_found(label):
    return Response({"detail": f"{label} not found."}, status=status.HTTP_404_NOT_FOUND)


def blocked(detail):
    return Response({"detail": detail}, status=status.HTTP_400_BAD_REQUEST)


class AdminSchoolDetailView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, school_id):
        school = School.objects.filter(pk=school_id).first()
        if school is None:
            return not_found("School")
        serializer = CreateSchoolSerializer(
            data=request.data, context={"instance": school}
        )
        serializer.is_valid(raise_exception=True)
        school.name = serializer.validated_data["name"]
        school.code = serializer.validated_data["code"]
        school.save(update_fields=["name", "code"])
        return Response({"school": SchoolSerializer(school).data})

    def delete(self, request, school_id):
        school = School.objects.filter(pk=school_id).first()
        if school is None:
            return not_found("School")
        if school.departments.exists():
            return blocked("Move or delete the departments in this school first.")
        school.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminDepartmentDetailView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, department_id):
        department = Department.objects.filter(pk=department_id).first()
        if department is None:
            return not_found("Department")
        serializer = CreateDepartmentSerializer(
            data=request.data, context={"instance": department}
        )
        serializer.is_valid(raise_exception=True)
        department.name = serializer.validated_data["name"]
        department.code = serializer.validated_data["code"]
        department.school_id = serializer.validated_data["school_id"]
        department.save(update_fields=["name", "code", "school"])
        department = Department.objects.select_related("school").get(pk=department.pk)
        return Response({"department": DepartmentSerializer(department).data})

    def delete(self, request, department_id):
        department = Department.objects.filter(pk=department_id).first()
        if department is None:
            return not_found("Department")
        if department.programs.exists():
            return blocked("Move or delete the programs in this department first.")
        if department.faculty_members.exists():
            return blocked("Move or delete the faculty in this department first.")
        department.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminProgramDetailView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def patch(self, request, program_id):
        program = Program.objects.filter(pk=program_id).first()
        if program is None:
            return not_found("Program")
        serializer = CreateProgramSerializer(
            data=request.data, context={"instance": program}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        program.name = data["name"]
        program.code = data["code"]
        program.department_id = data["department_id"]
        extras = program.semesters.filter(number__gt=data["duration_semesters"])
        if extras.exists():
            numbers = ", ".join(str(semester.number) for semester in extras)
            return blocked(
                f"Delete Semester {numbers} before reducing this program to {data['duration_semesters']} semesters."
            )
        program.duration_semesters = data["duration_semesters"]
        program.save(
            update_fields=["name", "code", "department", "duration_semesters"]
        )
        program = (
            Program.objects.select_related("department__school")
            .prefetch_related("semesters")
            .get(pk=program.pk)
        )
        return Response({"program": ProgramSerializer(program).data})

    def delete(self, request, program_id):
        program = Program.objects.filter(pk=program_id).first()
        if program is None:
            return not_found("Program")
        if program.students.exists():
            return blocked("Move or delete the students in this program first.")
        if program.subjects.exists():
            return blocked("Move or delete the subjects in this program first.")
        program.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminCreateSemesterView(APIView):
    permission_classes = [IsAdminRole]

    def post(self, request):
        serializer = CreateSemesterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        semester = Semester.objects.create(
            program=serializer.validated_data["program"],
            number=serializer.validated_data["number"],
        )
        return Response(
            {"semester": SemesterSerializer(semester).data},
            status=status.HTTP_201_CREATED,
        )


class AdminSemesterDetailView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, semester_id):
        semester = Semester.objects.filter(pk=semester_id).first()
        if semester is None:
            return not_found("Semester")
        serializer = CreateSemesterSerializer(
            data=request.data, context={"instance": semester}
        )
        serializer.is_valid(raise_exception=True)
        if (
            semester.students.exists() or semester.subjects.exists()
        ) and (
            serializer.validated_data["program"].id != semester.program_id
            or serializer.validated_data["number"] != semester.number
        ):
            return blocked(
                "This semester is still used by students or subjects."
            )
        semester.program = serializer.validated_data["program"]
        semester.number = serializer.validated_data["number"]
        semester.save(update_fields=["program", "number"])
        return Response({"semester": SemesterSerializer(semester).data})

    def delete(self, request, semester_id):
        semester = Semester.objects.filter(pk=semester_id).first()
        if semester is None:
            return not_found("Semester")
        if semester.students.exists() or semester.subjects.exists():
            return blocked("This semester is still used by students or subjects.")
        semester.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminStudentDetailView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def patch(self, request, user_id):
        user = User.objects.filter(pk=user_id, role=User.Role.STUDENT).first()
        if user is None:
            return not_found("Student")
        serializer = CreateStudentSerializer(
            data=request.data, context={"instance": user}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user.username = data["roll_no"]
        user.full_name = data["full_name"].strip()
        user.date_of_birth = data.get("date_of_birth")
        user.email = data.get("email", user.email)
        user.save(update_fields=["username", "full_name", "date_of_birth", "email"])
        profile = user.student_profile
        profile.roll_no = data["roll_no"]
        profile.program = data["program"]
        profile.semester = data["semester"]
        profile.save(update_fields=["roll_no", "program", "semester"])
        return Response({"user": UserSerializer(find_user(user.username)).data})

    def delete(self, request, user_id):
        user = User.objects.filter(pk=user_id, role=User.Role.STUDENT).first()
        if user is None:
            return not_found("Student")
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminFacultyDetailView(APIView):
    permission_classes = [IsAdminRole]

    @transaction.atomic
    def patch(self, request, user_id):
        user = User.objects.filter(pk=user_id, role=User.Role.FACULTY).first()
        if user is None:
            return not_found("Faculty member")
        serializer = CreateFacultySerializer(
            data=request.data, context={"instance": user}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user.username = data["emp_id"]
        user.full_name = data["full_name"].strip()
        user.date_of_birth = data.get("date_of_birth")
        user.email = data.get("email", user.email)
        user.save(update_fields=["username", "full_name", "date_of_birth", "email"])
        profile = user.faculty_profile
        profile.emp_id = data["emp_id"]
        profile.department_id = data["department_id"]
        profile.save(update_fields=["emp_id", "department"])
        return Response({"user": UserSerializer(find_user(user.username)).data})

    def delete(self, request, user_id):
        user = User.objects.filter(pk=user_id, role=User.Role.FACULTY).first()
        if user is None:
            return not_found("Faculty member")
        if user.subjects_taught.exists():
            return blocked("Reassign or delete this faculty member's subjects first.")
        if user.questions_created.exists():
            return blocked("Delete this faculty member's questions first.")
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminUserDetailView(APIView):
    permission_classes = [IsAdminRole]

    def delete(self, request, user_id):
        user = User.objects.filter(pk=user_id).first()
        if user is None:
            return not_found("User")
        if user.role == User.Role.ADMIN:
            return blocked("The administrator account cannot be deleted.")
        if user.role == User.Role.FACULTY:
            if user.subjects_taught.exists():
                return blocked("Reassign or delete this faculty member's subjects first.")
            if user.questions_created.exists():
                return blocked("Delete this faculty member's questions first.")
        user.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
