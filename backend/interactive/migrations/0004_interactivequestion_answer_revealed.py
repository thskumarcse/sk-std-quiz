from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("interactive", "0003_alter_interactiveoption_options_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="interactivequestion",
            name="answer_revealed",
            field=models.BooleanField(default=False),
        ),
    ]
