"""Read-only attendance reports; one validated scope for HTML and exports."""
import csv
import io
from datetime import date, timedelta
from urllib.parse import urlencode
from xml.sax.saxutils import escape
from django import forms
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q, F, Count
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from .models import Student, Batch, Attendance
from .access import teacher_session_filter
from .accounts import role_of
from .services import attendance_summary, student_summaries
from .views import common, csv_safe


def scopes(user):
    role = role_of(user)
    records = Attendance.objects.filter(session__attendance_finalized=True)
    students = Student.objects.all()
    batches = Batch.objects.all()
    if role == 'teacher':
        records = records.filter(teacher_session_filter(user, 'session__')).distinct()
        batches = batches.filter(Q(teachers=user) | Q(subjects__teachers=user)).distinct()
        students = students.filter(Q(batches__in=batches) | Q(attendance__in=records)).distinct()
    elif role == 'student':
        students = students.filter(user=user, active=True)
        records = records.filter(student__in=students)
        batches = batches.filter(students__in=students).distinct()
    elif role != 'admin':
        return students.none(), batches.none(), records.none()
    return students.order_by('name','pk'), batches.order_by('name'), records


class Filters(forms.Form):
    student = forms.ModelChoiceField(queryset=Student.objects.none(), required=False, empty_label='All students')
    batch = forms.ModelChoiceField(queryset=Batch.objects.none(), required=False, empty_label='All batches')
    mode = forms.ChoiceField(choices=[('range','Date range'),('specific','Specific Date')])
    start = forms.DateField(label='From', widget=forms.DateInput(attrs={'type':'date'}))
    end = forms.DateField(label='To', widget=forms.DateInput(attrs={'type':'date'}))
    specific_date = forms.DateField(label='Specific Date', required=False, widget=forms.DateInput(attrs={'type':'date'}))

    def __init__(self, params, user, students, batches, fixed=None):
        self.today = timezone.localdate()
        self.earliest = self.today - timedelta(days=364)  # 365 calendar dates including today.
        self.fixed = fixed
        self.staff = role_of(user) in ('admin','teacher')
        data = params.copy()
        data['mode'] = data.get('mode') or 'range'
        # Keep old from/to URLs compatible.
        data['start'] = data.get('start') or data.get('from') or self.today.replace(day=1).isoformat()
        data['end'] = data.get('end') or data.get('to') or self.today.isoformat()
        if fixed:
            data['student'] = str(fixed.pk)
        selected = students.filter(pk=data.get('student')).first() if str(data.get('student','')).isascii() and str(data.get('student','')).isdigit() and len(str(data.get('student',''))) <= 18 else None
        self.minimum = max(self.earliest, selected.joining_date) if selected and selected.joining_date else self.earliest
        if not (params.get('start') or params.get('from')):
            data['start'] = max(self.today.replace(day=1), self.minimum).isoformat()
        super().__init__(data)
        self.fields['student'].queryset = students
        self.fields['batch'].queryset = batches
        for key in ('start','end','specific_date'):
            self.fields[key].widget.attrs.update(min=self.minimum.isoformat(), max=self.today.isoformat())
        if fixed:
            self.fields['student'].widget = forms.HiddenInput()
        if not self.staff:
            self.fields['mode'].widget = forms.HiddenInput()
            self.fields['specific_date'].widget = forms.HiddenInput()
        if data['mode'] == 'specific':
            self.fields['start'].required = self.fields['end'].required = False

    def clean(self):
        d = super().clean()
        if d.get('mode') == 'specific':
            if not self.staff:
                raise forms.ValidationError('Specific Date is available only to administrators and teachers.')
            start = end = d.get('specific_date')
            if not start:
                self.add_error('specific_date','Choose a date.'); return d
        else:
            start, end = d.get('start'), d.get('end')
        if start and end:
            if start < self.minimum or end < self.minimum:
                raise forms.ValidationError(f'Dates must be on or after {self.minimum} (history limit / joining date).')
            if end > self.today or start > self.today:
                raise forms.ValidationError('Dates cannot be in the future.')
            if start > end:
                raise forms.ValidationError('From must be on or before To.')
            d['start'], d['end'] = start, end
        return d


def export(rows, fmt, start, end):
    headers = ['Student','Roll number','Present','Late','Absent','Excused','Attendance %']
    values = [[r['student__name'],r['student__roll_number'],r['present'],r['late'],r['absent'],r['excused'],r['percentage'] if r['percentage'] is not None else '—'] for r in rows]
    if fmt in ('csv','summary_csv'):
        response = HttpResponse(content_type='text/csv; charset=utf-8')
        response.write('\ufeff'); w = csv.writer(response);w.writerow(headers)
        w.writerows([[csv_safe(x) for x in row] for row in values])
        ext='csv'
    else:
        from reportlab.platypus import SimpleDocTemplate, Paragraph, LongTable, TableStyle, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        buf=io.BytesIO();styles=getSampleStyleSheet()
        cells=[[Paragraph(escape(str(v)),styles['BodyText']) for v in row] for row in [headers]+values]
        table=LongTable(cells,repeatRows=1,colWidths=[180,100,60,50,60,60,100])
        table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#edeaff')),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),9),('LINEBELOW',(0,0),(-1,-1),.3,colors.HexColor('#dce1ee'))]))
        story=[Paragraph('Student Attendance Summary',styles['Title']),Paragraph(f'{start} to {end} · Finalized attendance',styles['Normal']),Spacer(1,18),table]
        SimpleDocTemplate(buf,pagesize=landscape(A4),leftMargin=30,rightMargin=30).build(story)
        response=HttpResponse(buf.getvalue(),content_type='application/pdf');ext='pdf'
    response['Content-Disposition']=f'attachment; filename="attendance-{start}-{end}.{ext}"'
    return response


def report_page(request, fixed=None):
    students,batches,qs=scopes(request.user)
    form=Filters(request.GET,request.user,students,batches,fixed)
    valid=form.is_valid()
    rows=[];summary=None;counts=[];filter_query=''
    if valid:
        d=form.cleaned_data
        qs=qs.filter(session__starts_at__date__range=(d['start'],d['end']))
        if d.get('student'): qs=qs.filter(student=d['student'])
        if d.get('batch'): qs=qs.filter(session__batch=d['batch'])
        qs=qs.filter(Q(student__joining_date__isnull=True)|Q(session__starts_at__date__gte=F('student__joining_date')))
        rows=student_summaries(qs)
        summary=attendance_summary(qs.order_by())
        counts=qs.order_by().values('status').annotate(total=Count('pk'))
        filters={'start':d['start'].isoformat(),'end':d['end'].isoformat(),'mode':d['mode']}
        if d.get('specific_date'):filters['specific_date']=d['specific_date'].isoformat()
        if d.get('batch'):filters['batch']=d['batch'].pk
        if d.get('student'):filters['student']=d['student'].pk
        filter_query=urlencode(filters)
        for row in rows:
            row['detail_url']=reverse('student_detail',args=[row['student_id']])+'?'+filter_query+'#attendance-summary'
        fmt=request.GET.get('format')
        if fmt in ('csv','summary_csv','pdf'):return export(rows,fmt,d['start'],d['end'])
    page=Paginator(rows,settings.REPORT_PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request,'core/reports.html',{**common(request),'filter_form':form,'student':fixed,'student_rows':page,'page_obj':page,'counts':counts,'summary':summary,'filter_query':filter_query,'valid_filters':valid,'joining_dates':{str(s.pk): max(form.earliest,s.joining_date).isoformat() if s.joining_date else form.earliest.isoformat() for s in students},'earliest_date':form.earliest.isoformat(),'visible_student_batches':fixed.batches.filter(pk__in=batches.values('pk')) if fixed else []},status=200 if valid else 400)


@login_required
def reports(request):
    if role_of(request.user) not in ('admin','teacher'):return HttpResponseForbidden()
    return report_page(request)


@login_required
def student_detail(request,pk):
    if role_of(request.user) not in ('admin','teacher','student'):return HttpResponseForbidden()
    students,_,_=scopes(request.user)
    student=get_object_or_404(students.select_related('user'),pk=pk)
    return report_page(request,student)
