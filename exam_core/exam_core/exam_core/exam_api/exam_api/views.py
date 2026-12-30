import json
import random
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Institution, ExamSession, Question, StudentResult

def portal_home(request):
    return render(request, 'index.html')

# 1. ትምህርት ቤት / ተቋም መመዝገብ ወይም በኮድ መግባት (Institution Gateway)
@csrf_exempt
def institution_login_or_register(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=400)
    data = json.loads(request.body)
    code = data.get("school_code", "").strip().upper()
    action = data.get("action", "enter")

    if not code:
        return JsonResponse({"error": "የትምህርት ቤት ኮድ (School Code) ያስገቡ!"}, status=400)

    if action == "register":
        if Institution.objects.filter(school_code=code).exists():
            return JsonResponse({"error": "ይህ የትምህርት ቤት ኮድ ቀድሞ ተመዝግቧል! ሌላ ልዩ ኮድ ይምረጡ።"}, status=400)
        inst = Institution.objects.create(
            school_code=code,
            school_name=data.get("school_name", "Secondary School").strip(),
            logo_code=data.get("logo_code", code[:4]).strip().upper(),
            academic_year=data.get("academic_year", "2019 E.C. / 2026").strip(),
            admin_passcode=data.get("admin_passcode", "Ess@2026#Admin").strip(),
            student_username=data.get("student_username", "student").strip(),
            student_password=data.get("student_password", "1234").strip()
        )
    else:
        inst = Institution.objects.filter(school_code=code).first()
        if not inst:
            return JsonResponse({"error": "ይህ የትምህርት ቤት ኮድ አልተገኘም! አዲስ ከሆኑ ይመዝገቡ።"}, status=404)

    return JsonResponse({
        "status": "ok",
        "school": {
            "school_code": inst.school_code,
            "school_name": inst.school_name,
            "logo_code": inst.logo_code,
            "academic_year": inst.academic_year,
            "admin_passcode": inst.admin_passcode,
            "student_username": inst.student_username,
            "student_password": inst.student_password
        }
    })

# 2. ለተመረጠው ትምህርት ቤት ብቻ የነቃውን ፈተና መላክ (Strict Isolation)
def get_active_exam(request):
    code = request.GET.get("school_code", "").strip().upper()
    inst = Institution.objects.filter(school_code=code).first()
    if not inst:
        return JsonResponse({"status": "no_school"})

    exam = ExamSession.objects.filter(institution=inst, is_active=True).order_by('-created_at').first()
    if not exam:
        return JsonResponse({"status": "closed"})

    questions = list(exam.questions.all())
    random.shuffle(questions)

    q_list = [{
        "id": q.id,
        "q": q.text,
        "options": [q.option_a, q.option_b, q.option_c, q.option_d]
    } for q in questions]

    return JsonResponse({
        "status": "open",
        "exam": {
            "id": exam.id,
            "subject": exam.subject,
            "grade": exam.grade,
            "duration": exam.duration_minutes,
            "instructions": exam.instructions,
            "questions": q_list
        }
    })

# 3. መምህር ለራሱ ትምህርት ቤት ብቻ ፈተና ሲጭን (የሌላ ትምህርት ቤት ሳይነካ)
@csrf_exempt
def publish_exam(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=400)
    data = json.loads(request.body)
    code = data.get("school_code", "").strip().upper()
    inst = Institution.objects.filter(school_code=code).first()
    if not inst:
        return JsonResponse({"error": "Institution not found"}, status=404)

    ExamSession.objects.filter(institution=inst, is_active=True).update(is_active=False)

    exam = ExamSession.objects.create(
        institution=inst,
        subject=data.get("subject", "General"),
        grade=data.get("grade", "Grade 12"),
        duration_minutes=int(data.get("duration", 30)),
        instructions=data.get("instructions", ""),
        is_active=True
    )

    for item in data.get("questions", []):
        opts = item.get("options", ["", "", "", ""])
        Question.objects.create(
            exam=exam,
            text=item.get("q", ""),
            option_a=opts[0] if len(opts) > 0 else "",
            option_b=opts[1] if len(opts) > 1 else "",
            option_c=opts[2] if len(opts) > 2 else "",
            option_d=opts[3] if len(opts) > 3 else "",
            correct_answer=item.get("ans", "A")
        )

    return JsonResponse({"status": "published", "exam_id": exam.id, "subject": exam.subject})

# 4. ተማሪው ፈተናውን ሲጨርስ ለራሱ ትምህርት ቤት ዳታቤዝ ብቻ ማስገባት
@csrf_exempt
def submit_exam(request):
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=400)
    data = json.loads(request.body)
    code = data.get("school_code", "").strip().upper()
    inst = Institution.objects.filter(school_code=code).first()
    exam = ExamSession.objects.filter(institution=inst, id=data.get("exam_id")).first()

    if not inst or not exam:
        return JsonResponse({"error": "Exam or Institution not found"}, status=404)

    roll_no = data.get("roll_number", "").strip().upper()
    if StudentResult.objects.filter(institution=inst, exam=exam, roll_number=roll_no).exists():
        return JsonResponse({"error": "ALREADY_ATTEMPTED", "message": "በዚህ መለያ ቁጥር ቀድመው ተፈትነው ውጤት ስላዩ ድጋሚ መፈተን አይችሉም!"}, status=403)

    answers = data.get("answers", {})
    questions = exam.questions.all()
    score = sum(1 for q in questions if answers.get(str(q.id), "") == q.correct_answer)
    total = questions.count()
    pct = round((score / total) * 100, 1) if total > 0 else 0

    res = StudentResult.objects.create(
        institution=inst,
        exam=exam,
        full_name=data.get("full_name", "Student"),
        gender=data.get("gender", "Male"),
        section=data.get("section", ""),
        roll_number=roll_no,
        score=score,
        total_questions=total,
        percentage=pct,
        tab_warnings=int(data.get("tab_warnings", 0))
    )

    return JsonResponse({
        "status": "graded",
        "score": score,
        "total": total,
        "percentage": pct,
        "submitted_at": res.submitted_at.strftime("%Y-%m-%d %I:%M %p")
    })

# 5. ለመምህሩ የራሱን ትምህርት ቤት ውጤቶች ብቻ መመለስ (የሌላውን ፈጽሞ አያሳይም)
def get_results(request):
    code = request.GET.get("school_code", "").strip().upper()
    inst = Institution.objects.filter(school_code=code).first()
    if not inst:
        return JsonResponse({"results": []})

    subject_filter = request.GET.get("subject", "ALL")
    qs = StudentResult.objects.filter(institution=inst).select_related('exam').order_by('submitted_at')
    if subject_filter != "ALL":
        qs = qs.filter(exam__subject=subject_filter)

    results_list = [{
        "date": r.submitted_at.strftime("%Y-%m-%d %I:%M %p"),
        "subject": r.exam.subject,
        "section": r.section,
        "full_name": r.full_name,
        "gender": r.gender,
        "roll_number": r.roll_number,
        "score": f"{r.score}/{r.total_questions}",
        "percentage": f"{r.percentage}%",
        "warnings": r.tab_warnings
    } for r in qs]

    return JsonResponse({"results": results_list})
