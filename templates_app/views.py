from datetime import date, datetime, timedelta
import calendar

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import TemplateView

from activities.models import Activity, Tag
from schedule.models import Block
from calendar_sync.services import sync_block
from .models import Template, TemplateAssignment, TemplateBlock


class TemplatesListView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/templates_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['templates'] = Template.objects.filter(user=self.request.user).order_by('name')
        return context


class TemplateCreateView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Create Template'
        return context

    def post(self, request, *args, **kwargs):
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()

        if not name:
            messages.error(request, 'Name is required.')
            return render(request, self.template_name, {'form_title': 'Create Template'})

        template = Template.objects.create(
            user=request.user,
            name=name,
            description=description or None,
        )
        messages.success(request, 'Template created.')
        return redirect('templates_app:template_detail', pk=template.id)


def _time_to_minutes(value: str) -> int:
    if ':' not in value:
        return int(value)
    parts = value.split(':', 1)
    hours = int(parts[0])
    minutes = int(parts[1])
    if hours < 0 or hours > 23 or minutes < 0 or minutes > 59:
        raise ValueError('Invalid time')
    return hours * 60 + minutes


class TemplateEditView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        template = get_object_or_404(Template, id=kwargs.get('pk'), user=self.request.user)
        context['template'] = template
        context['form_title'] = 'Edit Template'
        return context

    def post(self, request, *args, **kwargs):
        template = get_object_or_404(Template, id=kwargs.get('pk'), user=request.user)
        name = request.POST.get('name', '').strip()
        description = request.POST.get('description', '').strip()

        if not name:
            messages.error(request, 'Name is required.')
            return render(request, self.template_name, {'template': template, 'form_title': 'Edit Template'})

        template.name = name
        template.description = description or None
        template.save()
        messages.success(request, 'Template updated.')
        return redirect('templates_app:template_detail', pk=template.id)


class TemplateDeleteView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_confirm_delete.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['template'] = get_object_or_404(Template, id=kwargs.get('pk'), user=self.request.user)
        return context

    def post(self, request, *args, **kwargs):
        template = get_object_or_404(Template, id=kwargs.get('pk'), user=request.user)
        template.delete()
        messages.success(request, 'Template deleted.')
        return redirect('templates_app:templates_list')


@login_required
def template_duplicate(request, pk):
    template = get_object_or_404(Template, id=pk, user=request.user)
    copy = Template.objects.create(
        user=request.user,
        name=f'{template.name} Copy',
        description=template.description,
    )
    for block in template.blocks.all():
        new_block = TemplateBlock.objects.create(
            template=copy,
            start_time_minutes=block.start_time_minutes,
            end_time_minutes=block.end_time_minutes,
            title=block.title,
            notes=block.notes,
            reminder_config=block.reminder_config,
        )
        new_block.activities.set(block.activities.all())
        new_block.tags.set(block.tags.all())
    messages.success(request, 'Template duplicated.')
    return redirect('templates_app:template_detail', pk=copy.id)


class TemplateDetailView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_detail.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        template = get_object_or_404(Template, id=kwargs.get('pk'), user=self.request.user)
        context['template'] = template
        blocks = list(template.blocks.all().order_by('start_time_minutes'))
        context['blocks'] = blocks
        context['blocks_list'] = blocks
        context['today'] = date.today().isoformat()
        context['activities'] = Activity.objects.filter(user=self.request.user, is_archived=False).order_by('name')
        context['tags'] = Tag.objects.filter(user=self.request.user).order_by('name')
        return context


class TemplateBlockCreateView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_block_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        template = get_object_or_404(Template, id=kwargs.get('template_id'), user=self.request.user)
        context['template'] = template
        context['form_title'] = 'Add Template Block'
        context['activities'] = Activity.objects.filter(user=self.request.user, is_archived=False).order_by('name')
        context['tags'] = Tag.objects.filter(user=self.request.user).order_by('name')
        return context

    def post(self, request, *args, **kwargs):
        template = get_object_or_404(Template, id=kwargs.get('template_id'), user=request.user)
        start = request.POST.get('start_time')
        end = request.POST.get('end_time')
        title = request.POST.get('title', '').strip()
        notes = request.POST.get('notes', '').strip()
        activity_ids = request.POST.getlist('activities')
        tag_ids = request.POST.getlist('tags')

        if not start or not end or not activity_ids:
            messages.error(request, 'Start, end, and at least one activity are required.')
            return redirect('templates_app:template_block_create', template_id=template.id)

        try:
            start_value = _time_to_minutes(start)
            end_value = _time_to_minutes(end)
        except ValueError:
            messages.error(request, 'Start and end must be valid times.')
            return redirect('templates_app:template_block_create', template_id=template.id)

        if end_value <= start_value:
            messages.error(request, 'End time must be after start time.')
            return redirect('templates_app:template_block_create', template_id=template.id)

        block = TemplateBlock.objects.create(
            template=template,
            start_time_minutes=start_value,
            end_time_minutes=end_value,
            title=title or None,
            notes=notes or None,
        )
        block.activities.set(Activity.objects.filter(id__in=activity_ids, user=request.user))
        block.tags.set(Tag.objects.filter(id__in=tag_ids, user=request.user))
        messages.success(request, 'Template block added.')
        return redirect('templates_app:template_detail', pk=template.id)


class TemplateBlockEditView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_block_form.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        block = get_object_or_404(
            TemplateBlock,
            id=kwargs.get('pk'),
            template__user=self.request.user,
        )
        context['block'] = block
        context['template'] = block.template
        context['form_title'] = 'Edit Template Block'
        context['activities'] = Activity.objects.filter(user=self.request.user, is_archived=False).order_by('name')
        context['tags'] = Tag.objects.filter(user=self.request.user).order_by('name')
        return context

    def post(self, request, *args, **kwargs):
        block = get_object_or_404(
            TemplateBlock,
            id=kwargs.get('pk'),
            template__user=request.user,
        )
        start = request.POST.get('start_time')
        end = request.POST.get('end_time')
        title = request.POST.get('title', '').strip()
        notes = request.POST.get('notes', '').strip()
        activity_ids = request.POST.getlist('activities')
        tag_ids = request.POST.getlist('tags')

        if not start or not end or not activity_ids:
            messages.error(request, 'Start, end, and at least one activity are required.')
            return redirect('templates_app:template_block_edit', pk=block.id)

        try:
            start_value = _time_to_minutes(start)
            end_value = _time_to_minutes(end)
        except ValueError:
            messages.error(request, 'Start and end must be valid times.')
            return redirect('templates_app:template_block_edit', pk=block.id)

        if end_value <= start_value:
            messages.error(request, 'End time must be after start time.')
            return redirect('templates_app:template_block_edit', pk=block.id)

        block.start_time_minutes = start_value
        block.end_time_minutes = end_value
        block.title = title or None
        block.notes = notes or None
        block.save()
        block.activities.set(Activity.objects.filter(id__in=activity_ids, user=request.user))
        block.tags.set(Tag.objects.filter(id__in=tag_ids, user=request.user))
        messages.success(request, 'Template block updated.')
        return redirect('templates_app:template_detail', pk=block.template.id)


class TemplateBlockDeleteView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_block_confirm_delete.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        block = get_object_or_404(
            TemplateBlock,
            id=kwargs.get('pk'),
            template__user=self.request.user,
        )
        context['block'] = block
        return context

    def post(self, request, *args, **kwargs):
        block = get_object_or_404(
            TemplateBlock,
            id=kwargs.get('pk'),
            template__user=request.user,
        )
        template_id = block.template.id
        block.delete()
        messages.success(request, 'Template block deleted.')
        return redirect('templates_app:template_detail', pk=template_id)


class TemplateApplyView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/template_apply.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        template = get_object_or_404(Template, id=kwargs.get('pk'), user=self.request.user)
        context['template'] = template
        context['today'] = date.today().isoformat()
        return context

    def post(self, request, *args, **kwargs):
        template = get_object_or_404(Template, id=kwargs.get('pk'), user=request.user)
        target_date = request.POST.get('date')
        policy = request.POST.get('policy', 'merge_into_day')
        conflict_resolution = request.POST.get('conflict_resolution', 'allow_overlaps')

        if not target_date:
            messages.error(request, 'Date is required.')
            return redirect('templates_app:template_apply', pk=template.id)

        try:
            target_date_value = date.fromisoformat(target_date)
        except ValueError:
            messages.error(request, 'Date is invalid.')
            return redirect('templates_app:template_apply', pk=template.id)

        if policy == 'replace_day':
            Block.objects.filter(user=request.user, date=target_date_value).delete()
            TemplateAssignment.objects.filter(user=request.user, date=target_date_value).delete()

        assignment, _ = TemplateAssignment.objects.get_or_create(
            user=request.user,
            date=target_date_value,
            defaults={
                'policy': policy,
                'conflict_resolution': conflict_resolution,
            },
        )
        assignment.policy = policy
        assignment.conflict_resolution = conflict_resolution
        assignment.save()
        assignment.templates.add(template)

        for block in template.blocks.all():
            new_block = Block.objects.create(
                user=request.user,
                date=target_date_value,
                start_time_minutes=block.start_time_minutes,
                end_time_minutes=block.end_time_minutes,
                title=block.title,
                notes=block.notes,
                source='template_applied',
                template_assignment=assignment,
                reminder_config=block.reminder_config or [],
            )
            new_block.activities.set(block.activities.all())
            new_block.tags.set(block.tags.all())
            try:
                sync_block(new_block, operation='create')
            except Exception:
                pass

        messages.success(request, 'Template applied to day.')
        return redirect('templates_app:template_detail', pk=template.id)


class TemplateWeekView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/week.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        date_param = self.kwargs.get('date')
        if date_param:
            selected_date = datetime.strptime(date_param, '%Y-%m-%d').date()
        else:
            selected_date = date.today()

        week_start = selected_date - timedelta(days=selected_date.weekday())
        week_dates = [week_start + timedelta(days=i) for i in range(7)]
        assignments = TemplateAssignment.objects.filter(
            user=self.request.user,
            date__range=(week_dates[0], week_dates[-1]),
        ).prefetch_related('templates').order_by('date')

        assignments_by_date = {day: [] for day in week_dates}
        for assignment in assignments:
            assignments_by_date.setdefault(assignment.date, []).append(assignment)

        context['week_start'] = week_start
        context['week_end'] = week_dates[-1]
        context['week_dates'] = week_dates
        context['assignments_by_date'] = assignments_by_date
        context['prev_week'] = week_start - timedelta(days=7)
        context['next_week'] = week_start + timedelta(days=7)
        return context


@login_required
def save_day_as_template(request):
    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        date_str = request.POST.get('date')
        include_titles = request.POST.get('include_titles') == 'on'
        include_notes = request.POST.get('include_notes') == 'on'
        include_tags = request.POST.get('include_tags') == 'on'
        include_reminders = request.POST.get('include_reminders') == 'on'

        if not name:
            messages.error(request, 'Name is required.')
            return redirect('templates_app:save_day_as_template')

        try:
            selected_date = date.fromisoformat(date_str)
        except ValueError:
            messages.error(request, 'Date is invalid.')
            return redirect('templates_app:save_day_as_template')

        blocks = Block.objects.filter(user=request.user, date=selected_date).order_by('start_time_minutes')
        if not blocks.exists():
            messages.error(request, 'No blocks found for that day.')
            return redirect('templates_app:save_day_as_template')

        template = Template.objects.create(
            user=request.user,
            name=name,
            description=f'Saved from {selected_date}',
        )

        for block in blocks:
            template_block = TemplateBlock.objects.create(
                template=template,
                start_time_minutes=block.start_time_minutes,
                end_time_minutes=block.end_time_minutes,
                title=block.title if include_titles else None,
                notes=block.notes if include_notes else None,
                reminder_config=block.reminder_config if include_reminders else [],
            )
            template_block.activities.set(block.activities.all())
            if include_tags:
                template_block.tags.set(block.tags.all())

        messages.success(request, 'Template created from day.')
        return redirect('templates_app:template_detail', pk=template.id)

    return render(request, 'templates_app/save_day.html', {'today': date.today().isoformat()})


class TemplateCalendarView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/calendar.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        year = self.kwargs.get('year')
        month = self.kwargs.get('month')
        today = date.today()

        if year and month:
            current = date(int(year), int(month), 1)
        else:
            current = date(today.year, today.month, 1)

        cal = calendar.Calendar(firstweekday=0)
        month_days = list(cal.monthdatescalendar(current.year, current.month))
        start_date = month_days[0][0]
        end_date = month_days[-1][-1]

        assignments = TemplateAssignment.objects.filter(
            user=self.request.user,
            date__range=(start_date, end_date),
        ).prefetch_related('templates').order_by('date')

        assignments_by_date = {}
        for assignment in assignments:
            assignments_by_date.setdefault(assignment.date, []).append(assignment)

        prev_month = (current.replace(day=1) - timedelta(days=1)).replace(day=1)
        next_month = (current.replace(day=28) + timedelta(days=4)).replace(day=1)

        context['current_month'] = current
        context['month_days'] = month_days
        context['assignments_by_date'] = assignments_by_date
        context['prev_month'] = prev_month
        context['next_month'] = next_month
        context['today'] = today
        return context


class TemplateCalendarDayView(LoginRequiredMixin, TemplateView):
    template_name = 'templates_app/calendar_day.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_date = date.fromisoformat(self.kwargs.get('date'))
        assignment, _ = TemplateAssignment.objects.get_or_create(
            user=self.request.user,
            date=selected_date,
        )
        templates = Template.objects.filter(user=self.request.user).order_by('name')
        context['selected_date'] = selected_date
        context['assignment'] = assignment
        context['templates'] = templates
        return context

    def post(self, request, *args, **kwargs):
        selected_date = date.fromisoformat(self.kwargs.get('date'))
        assignment, _ = TemplateAssignment.objects.get_or_create(
            user=request.user,
            date=selected_date,
        )
        action = request.POST.get('action')
        template_id = request.POST.get('template_id')

        if action == 'add' and template_id:
            template = get_object_or_404(Template, id=template_id, user=request.user)
            assignment.templates.add(template)
            messages.success(request, 'Template added to day.')
        elif action == 'remove' and template_id:
            template = get_object_or_404(Template, id=template_id, user=request.user)
            assignment.templates.remove(template)
            messages.success(request, 'Template removed from day.')
        elif action == 'clear':
            assignment.templates.clear()
            assignment.delete()
            messages.success(request, 'Day cleared.')
        else:
            messages.error(request, 'Invalid action.')

        return redirect('templates_app:template_calendar_day', date=selected_date.isoformat())
