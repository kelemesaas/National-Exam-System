from django.db import models

class Institution(models.Model):
    school_code = models.CharField(max_length=50, unique=True)  # ለምሳሌ: ESS2019, SODO2019
    school_name = models.CharField(max_length=255)
    logo_code = models.CharField(max_length=20, default="SCH")
    academic_year = models.CharField(max_length=50, default="2019 E.C. / 2026")
    admin_passcode = models.CharField(max_length=100, default="Ess@2026#Admin")
    student_username = models.CharField(max_length=100, default="student")
    student_password = models.CharField(max_length=100, default="1234")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.school_name} ({self.school_code})"

class ExamSession(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='exams')
    subject = models.CharField(max_length=150)
    grade = models.CharField(max_length=50)
    duration_minutes = models.IntegerField(default=30)
    instructions = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

class Question(models.Model):
    exam = models.ForeignKey(ExamSession, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    option_a = models.CharField(max_length=500)
    option_b = models.CharField(max_length=500)
    option_c = models.CharField(max_length=500)
    option_d = models.CharField(max_length=500)
    correct_answer = models.CharField(max_length=5)

class StudentResult(models.Model):
    institution = models.ForeignKey(Institution, on_delete=models.CASCADE, related_name='results')
    exam = models.ForeignKey(ExamSession, on_delete=models.CASCADE)
    full_name = models.CharField(max_length=200)
    gender = models.CharField(max_length=20)
    section = models.CharField(max_length=50)
    roll_number = models.CharField(max_length=50)
    score = models.IntegerField()
    total_questions = models.IntegerField()
    percentage = models.FloatField()
    tab_warnings = models.IntegerField(default=0)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('institution', 'exam', 'roll_number')
        ordering = ['submitted_at']
