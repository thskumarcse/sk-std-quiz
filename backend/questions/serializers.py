from rest_framework import serializers

from accounts.models import User
from questions.models import Option, Question
from subjects.models import Subject

OPTION_LABELS = ["A", "B", "C", "D"]


class OptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Option
        fields = ["id", "label", "option_text", "is_correct"]


class QuestionSerializer(serializers.ModelSerializer):
    options = OptionSerializer(many=True, read_only=True)
    subject_code = serializers.CharField(source="subject.code", read_only=True)
    subject_name = serializers.CharField(source="subject.name", read_only=True)
    created_by_name = serializers.CharField(source="created_by.full_name", read_only=True)
    created_by_username = serializers.CharField(source="created_by.username", read_only=True)

    class Meta:
        model = Question
        fields = [
            "id",
            "subject",
            "subject_code",
            "subject_name",
            "question_text",
            "difficulty",
            "marks",
            "options",
            "created_by_name",
            "created_by_username",
            "created_at",
            "updated_at",
        ]


class QuestionWriteSerializer(serializers.Serializer):
    subject_id = serializers.IntegerField()
    question_text = serializers.CharField()
    difficulty = serializers.ChoiceField(choices=Question.Difficulty.choices)
    marks = serializers.IntegerField(min_value=1, max_value=100)
    options = serializers.ListField(child=serializers.DictField(), min_length=4, max_length=4)
    correct_label = serializers.ChoiceField(choices=OPTION_LABELS)

    def validate_subject_id(self, value):
        user = self.context["request"].user
        subjects = Subject.objects.filter(pk=value)
        if user.role != User.Role.ADMIN:
            subjects = subjects.filter(faculty=user)
        subject = subjects.first()
        if subject is None:
            raise serializers.ValidationError("Select a subject assigned to you.")
        return value

    def validate_options(self, value):
        labels = []
        cleaned = []
        for item in value:
            label = str(item.get("label", "")).strip().upper()
            text = str(item.get("option_text", "")).strip()
            if label not in OPTION_LABELS:
                raise serializers.ValidationError("Each option must be labelled A, B, C or D.")
            if not text:
                raise serializers.ValidationError("Every option needs text.")
            labels.append(label)
            cleaned.append({"label": label, "option_text": text})
        if sorted(labels) != OPTION_LABELS:
            raise serializers.ValidationError("Provide exactly one option each for A, B, C and D.")
        return cleaned

    def validate_question_text(self, value):
        text = value.strip()
        if not text:
            raise serializers.ValidationError("Enter the question text.")
        return text
