from rest_framework import serializers


class OptionWriteSerializer(serializers.Serializer):
    option_text = serializers.CharField(max_length=300)

    def validate_option_text(self, value):
        text = value.strip()
        if not text:
            raise serializers.ValidationError("Enter the option text.")
        return text


class QuestionWriteSerializer(serializers.Serializer):
    question_text = serializers.CharField()
    answer_view = serializers.CharField(required=False, allow_blank=True)
    options = OptionWriteSerializer(many=True)

    def validate_question_text(self, value):
        text = value.strip()
        if not text:
            raise serializers.ValidationError("Enter the question.")
        return text

    def validate_answer_view(self, value):
        return (value or "").strip()

    def validate_options(self, value):
        if len(value) < 2:
            raise serializers.ValidationError("Add at least 2 options.")
        return value


class InteractiveQuizWriteSerializer(serializers.Serializer):
    title = serializers.CharField(max_length=200)
    questions = QuestionWriteSerializer(many=True)

    def validate_title(self, value):
        title = value.strip()
        if not title:
            raise serializers.ValidationError("Enter a title.")
        return title

    def validate_questions(self, value):
        if not value:
            raise serializers.ValidationError("Add at least one question.")
        return value
