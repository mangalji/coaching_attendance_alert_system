from datetime import timedelta
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from .models import Student, Profile, Batch, Subject, Session, Attendance

class ReportingTests(TestCase):
    def setUp(self):
        U=get_user_model();self.admin=U.objects.create_user('admin');Profile.objects.create(user=self.admin,role='admin')
        self.teacher=U.objects.create_user('teacher');Profile.objects.create(user=self.teacher,role='teacher')
        self.studentuser=U.objects.create_user('student');Profile.objects.create(user=self.studentuser,role='student')
        self.today=timezone.localdate();self.batch=Batch.objects.create(name='Allowed');self.batch.teachers.add(self.teacher)
        self.other=Batch.objects.create(name='Private')
        self.s=Student.objects.create(name='Aarav',roll_number='1',joining_date=self.today-timedelta(days=60),user=self.studentuser);self.s.batches.add(self.batch)
        self.hidden=Student.objects.create(name='Hidden',roll_number='2',joining_date=self.today-timedelta(days=60));self.hidden.batches.add(self.other)
        for b,s in [(self.batch,self.s),(self.other,self.hidden)]:
            t=timezone.now()-timedelta(hours=1);session=Session.objects.create(batch=b,starts_at=t,ends_at=t+timedelta(minutes=30),attendance_finalized=True);Attendance.objects.create(session=session,student=s,status='present')
        self.client.force_login(self.admin)
    def test_month_default_and_matching_removed(self):
        r=self.client.get('/reports/');self.assertEqual(r.status_code,200);self.assertEqual(r.context['filter_form'].cleaned_data['start'],self.today.replace(day=1));self.assertNotContains(r,'Matching attendance records');self.assertContains(r,'Download Report')
    def test_student_and_exports(self):
        for fmt in ['csv','pdf']:
            r=self.client.get('/reports/',{'student':self.s.pk,'format':fmt});self.assertEqual(r.status_code,200)
            if fmt=='pdf':self.assertTrue(r.content.startswith(b'%PDF'))
            else:self.assertIn(b'Aarav',r.content);self.assertNotIn(b'Hidden',r.content)
    def test_teacher_scope(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(f'/students/{self.hidden.pk}/').status_code,404)
        self.assertEqual(self.client.get('/reports/',{'student':self.hidden.pk,'format':'csv'}).status_code,400)
        r=self.client.get('/reports/');self.assertContains(r,'Aarav');self.assertNotContains(r,'Hidden')
    def test_student_self_only(self):
        self.client.force_login(self.studentuser)
        self.assertEqual(self.client.get('/reports/').status_code,403)
        self.assertEqual(self.client.get(f'/students/{self.hidden.pk}/').status_code,404)
        r=self.client.get(f'/students/{self.s.pk}/');self.assertEqual(r.status_code,200);self.assertNotContains(r,'<option value="specific">')
        self.assertEqual(self.client.get(f'/students/{self.s.pk}/',{'mode':'specific','specific_date':self.today}).status_code,400)
    def test_bounds_and_bad_dates(self):
        for params in [{'start':'nonsense'},{'start':self.today-timedelta(days=365)},{'end':self.today+timedelta(days=1)},{'start':self.today,'end':self.today-timedelta(days=1)},{'student':self.s.pk,'start':self.s.joining_date-timedelta(days=1)}]:
            self.assertEqual(self.client.get('/reports/',params).status_code,400,params)
    def test_specific_date(self):
        r=self.client.get('/reports/',{'mode':'specific','specific_date':self.today});self.assertEqual(r.status_code,200);self.assertEqual(r.context['filter_form'].cleaned_data['start'],self.today)
    def test_details_carry_filters(self):
        r=self.client.get('/reports/',{'student':self.s.pk,'start':self.today,'end':self.today});url=r.context['student_rows'][0]['detail_url'];r=self.client.get(url);self.assertEqual(r.status_code,200);self.assertEqual(r.context['filter_form'].cleaned_data['start'],self.today)
    def test_subject_teacher_scope(self):
        self.batch.teachers.clear();subject=Subject.objects.create(batch=self.batch,name='Math');subject.teachers.add(self.teacher);Session.objects.filter(batch=self.batch).update(subject=subject);self.client.force_login(self.teacher)
        self.assertContains(self.client.get('/reports/'),'Aarav');self.assertEqual(self.client.get(f'/students/{self.s.pk}/').status_code,200)
    def test_unknown_joining_date_keeps_history(self):
        self.s.joining_date=None;self.s.save()
        self.assertEqual(self.client.get('/reports/',{'student':self.s.pk,'start':self.today-timedelta(days=364)}).status_code,200)
    def test_export_not_limited_to_page(self):
        with self.settings(REPORT_PAGE_SIZE=1):
            r=self.client.get('/reports/',{'format':'csv','page':2});self.assertIn(b'Aarav',r.content);self.assertIn(b'Hidden',r.content)
    def test_draft_not_in_official_report(self):
        Session.objects.all().update(attendance_finalized=False)
        r=self.client.get('/reports/');self.assertEqual(len(r.context['student_rows']),0)
    def test_old_status_parameter_does_not_distort_percentage(self):
        r=self.client.get('/reports/',{'status':'absent'});self.assertEqual(r.context['summary']['percentage'],100)
    def test_joining_date_excludes_pre_join_records_in_all_students(self):
        self.s.joining_date=self.today+timedelta(days=1);self.s.save()
        r=self.client.get('/reports/');self.assertEqual(len(r.context['student_rows']),1)
