from django.db.models import Count
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsAdminRole, IsFacultyRole
from subjects.models import Subject
from subjects.serializers import SubjectSerializer, SubjectWriteSerializer


class SubjectListView(APIView):
    def get_permissions(self):
        if self.request.method == "POST":
            return [IsAdminRole()]
        return [IsFacultyRole()]

    def get(self, request):
        subjects = (
            Subject.objects.filter(faculty=request.user)
            .select_related("program", "semester", "faculty")
            .annotate(question_count=Count("questions"))
        )
        return Response({"subjects": SubjectSerializer(subjects, many=True).data})

    def post(self, request):
        serializer = SubjectWriteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        subject = Subject.objects.create(
            name=data["name"].strip(),
            code=data["code"],
            program=data["program"],
            semester=data["semester"],
            faculty_id=data["faculty_id"],
        )
        subject = (
            Subject.objects.select_related("program", "semester", "faculty")
            .annotate(question_count=Count("questions"))
            .get(pk=subject.pk)
        )
        return Response(
            {"subject": SubjectSerializer(subject).data},
            status=status.HTTP_201_CREATED,
        )


class AdminSubjectDetailView(APIView):
    permission_classes = [IsAdminRole]

    def patch(self, request, subject_id):
        subject = Subject.objects.filter(pk=subject_id).first()
        if subject is None:
            return Response(
                {"detail": "Subject not found."}, status=status.HTTP_404_NOT_FOUND
            )
        serializer = SubjectWriteSerializer(
            data=request.data, context={"instance": subject}
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        subject.name = data["name"].strip()
        subject.code = data["code"]
        subject.program = data["program"]
        subject.semester = data["semester"]
        subject.faculty_id = data["faculty_id"]
        subject.save(
            update_fields=["name", "code", "program", "semester", "faculty"]
        )
        subject = (
            Subject.objects.select_related("program", "semester", "faculty")
            .annotate(question_count=Count("questions"))
            .get(pk=subject.pk)
        )
        return Response({"subject": SubjectSerializer(subject).data})

    def delete(self, request, subject_id):
        subject = Subject.objects.filter(pk=subject_id).first()
        if subject is None:
            return Response(
                {"detail": "Subject not found."}, status=status.HTTP_404_NOT_FOUND
            )
        if subject.questions.exists():
            return Response(
                {"detail": "This subject still has questions. Open Questions to review and delete them."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        subject.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class AdminSubjectListView(APIView):
    permission_classes = [IsAdminRole]

    def get(self, request):
        subjects = (
            Subject.objects.select_related("program", "semester", "faculty")
            .annotate(question_count=Count("questions"))
        )
        faculty = User.objects.filter(
            role__in=[User.Role.FACULTY, User.Role.ADMIN]
        ).select_related("faculty_profile__department").order_by("full_name")
        return Response(
            {
                "subjects": SubjectSerializer(subjects, many=True).data,
                "faculty": [
                    {
                        "id": user.id,
                        "username": user.username,
                        "full_name": user.full_name,
                        "role": user.role,
                        "department_code": (
                            user.faculty_profile.department.code
                            if user.role == User.Role.FACULTY
                            else ""
                        ),
                    }
                    for user in faculty
                ],
            }
        )
