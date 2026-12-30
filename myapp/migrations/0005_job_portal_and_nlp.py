from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('myapp', '0004_alter_useraccount_role'),
    ]

    operations = [
        migrations.RenameModel(
            old_name='Internship',
            new_name='Job',
        ),
        migrations.RemoveField(
            model_name='job',
            name='duration',
        ),
        migrations.RemoveField(
            model_name='job',
            name='stipend',
        ),
        migrations.AddField(
            model_name='job',
            name='qualification',
            field=models.CharField(default='Any Graduate', max_length=255),
        ),
        migrations.AddField(
            model_name='job',
            name='experience',
            field=models.CharField(default='0-1 years', max_length=100),
        ),
        migrations.AddField(
            model_name='job',
            name='job_type',
            field=models.CharField(
                choices=[
                    ('Full-Time', 'Full-Time'),
                    ('Part-Time', 'Part-Time'),
                    ('Contract', 'Contract'),
                    ('Remote', 'Remote'),
                    ('Hybrid', 'Hybrid'),
                ],
                default='Full-Time',
                max_length=50,
            ),
        ),
        migrations.AddField(
            model_name='job',
            name='application_deadline',
            field=models.DateField(blank=True, null=True),
        ),
        migrations.AlterUniqueTogether(
            name='application',
            unique_together=set(),
        ),
        migrations.RenameField(
            model_name='application',
            old_name='internship',
            new_name='job',
        ),
        migrations.AlterField(
            model_name='application',
            name='job',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='applications', to='myapp.job'),
        ),
        migrations.AlterField(
            model_name='application',
            name='student',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='applications', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name='application',
            name='name',
            field=models.CharField(blank=True, default='', max_length=150),
        ),
        migrations.AlterField(
            model_name='application',
            name='email',
            field=models.EmailField(blank=True, default='', max_length=254),
        ),
        migrations.AlterField(
            model_name='application',
            name='phone',
            field=models.CharField(blank=True, default='', max_length=20),
        ),
        migrations.AlterField(
            model_name='application',
            name='address',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AlterField(
            model_name='application',
            name='status',
            field=models.CharField(
                choices=[
                    ('Applied', 'Applied'),
                    ('Under Review', 'Under Review'),
                    ('Shortlisted', 'Shortlisted'),
                    ('Accepted', 'Accepted'),
                    ('Rejected', 'Rejected'),
                ],
                default='Applied',
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_name',
            field=models.CharField(blank=True, default='', max_length=150),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_email',
            field=models.EmailField(blank=True, default='', max_length=150),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_phone',
            field=models.CharField(blank=True, default='', max_length=50),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_skills',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_qualification',
            field=models.CharField(blank=True, default='', max_length=255),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_experience',
            field=models.CharField(blank=True, default='', max_length=100),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_experience_years',
            field=models.FloatField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='application',
            name='extracted_text',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='application',
            name='match_percentage',
            field=models.FloatField(default=0.0),
        ),
        migrations.AddField(
            model_name='application',
            name='matched_skills',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='application',
            name='missing_skills',
            field=models.TextField(blank=True, default=''),
        ),
        migrations.AddField(
            model_name='application',
            name='match_details',
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.AddField(
            model_name='application',
            name='cv_extracted_at',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterUniqueTogether(
            name='application',
            unique_together={('student', 'job')},
        ),
    ]
