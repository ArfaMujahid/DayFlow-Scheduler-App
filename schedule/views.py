from datetime import datetime, timedelta, time

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils import timezone
from django.shortcuts import render
from django.views.generic import CreateView, DeleteView, DetailView, ListView, UpdateView, TemplateView

from activities.models import Activity
from .forms import BlockForm
from .models import Block
from calendar_sync.services import sync_block

class ScheduleView(LoginRequiredMixin, ListView):
    """Main schedule view showing today's timeline"""
    model = Block
    template_name = 'schedule/schedule.html'
    context_object_name = 'blocks'

    def get_queryset(self):
        today = timezone.now().date()
        return Block.objects.filter(user=self.request.user, date=today).order_by('start_time_minutes')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['today'] = timezone.now().date()
        context['selected_date'] = context['today']
        context['blocks_list'] = list(context['blocks'])
        context.update(build_schedule_context(self.request.user, context['selected_date'], context['blocks']))
        return context

class DayScheduleView(LoginRequiredMixin, DetailView):
    """Schedule view for specific date"""
    model = Block
    template_name = 'schedule/schedule.html'
    context_object_name = 'blocks'

    def get_object(self, queryset=None):
        return None  # We're not getting a single object

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        selected_date = datetime.strptime(self.kwargs['date'], '%Y-%m-%d').date()
        context['blocks'] = Block.objects.filter(
            user=self.request.user,
            date=selected_date
        ).order_by('start_time_minutes')
        context['blocks_list'] = list(context['blocks'])
        context['selected_date'] = selected_date
        context['today'] = timezone.now().date()
        context.update(build_schedule_context(self.request.user, selected_date, context['blocks']))
        return context


class WeekScheduleView(LoginRequiredMixin, TemplateView):
    template_name = 'schedule/week.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        date_param = self.kwargs.get('date')
        if date_param:
            selected_date = datetime.strptime(date_param, '%Y-%m-%d').date()
        else:
            selected_date = timezone.now().date()

        week_start = selected_date - timedelta(days=selected_date.weekday())
        week_dates = [week_start + timedelta(days=i) for i in range(7)]
        blocks = Block.objects.filter(
            user=self.request.user,
            date__range=(week_dates[0], week_dates[-1]),
        ).order_by('date', 'start_time_minutes')

        blocks_by_date = {day: [] for day in week_dates}
        for block in blocks:
            blocks_by_date.setdefault(block.date, []).append(block)

        context['week_start'] = week_start
        context['week_end'] = week_dates[-1]
        context['week_dates'] = week_dates
        context['blocks_by_date'] = blocks_by_date
        context['prev_week'] = week_start - timedelta(days=7)
        context['next_week'] = week_start + timedelta(days=7)
        return context

class BlockCreateView(LoginRequiredMixin, CreateView):
    """Create a new time block"""
    model = Block
    form_class = BlockForm
    template_name = 'schedule/block_form.html'
    success_url = reverse_lazy('schedule:schedule')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def get_initial(self):
        initial = super().get_initial()
        date_str = self.request.GET.get('date')
        start_time_str = self.request.GET.get('start_time')
        end_time_str = self.request.GET.get('end_time')
        if date_str:
            try:
                initial['date'] = datetime.strptime(date_str, '%Y-%m-%d').date()
            except ValueError:
                initial['date'] = timezone.now().date()
        else:
            initial['date'] = timezone.now().date()
        if start_time_str:
            try:
                initial['start_time'] = time.fromisoformat(start_time_str)
            except ValueError:
                pass
        if end_time_str:
            try:
                initial['end_time'] = time.fromisoformat(end_time_str)
            except ValueError:
                pass
        return initial

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, 'Block created successfully!')
        response = super().form_valid(form)
        try:
            sync_block(self.object, operation='create')
        except Exception:
            pass
        return response

class BlockEditView(LoginRequiredMixin, UpdateView):
    """Edit an existing time block"""
    model = Block
    form_class = BlockForm
    template_name = 'schedule/block_form.html'
    success_url = reverse_lazy('schedule:schedule')

    def get_queryset(self):
        return Block.objects.filter(user=self.request.user)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, 'Block updated successfully!')
        response = super().form_valid(form)
        try:
            sync_block(self.object, operation='update')
        except Exception:
            pass
        return response

class BlockDeleteView(LoginRequiredMixin, DeleteView):
    """Delete a time block"""
    model = Block
    template_name = 'schedule/block_confirm_delete.html'
    success_url = reverse_lazy('schedule:schedule')

    def get_queryset(self):
        return Block.objects.filter(user=self.request.user)

    def delete(self, request, *args, **kwargs):
        block = self.get_object()
        try:
            sync_block(block, operation='delete')
        except Exception:
            pass
        messages.success(request, 'Block deleted successfully!')
        return super().delete(request, *args, **kwargs)

def batch_shift_blocks(request):
    """Shift multiple blocks by time delta"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        block_ids = request.POST.getlist('block_ids[]')
        delta_minutes = int(request.POST.get('delta_minutes', 0))

        blocks = Block.objects.filter(id__in=block_ids, user=request.user)
        updated_count = 0

        for block in blocks:
            block.start_time_minutes += delta_minutes
            block.end_time_minutes += delta_minutes
            block.save()
            updated_count += 1

        return JsonResponse({
            'success': True,
            'updated_count': updated_count
        })

    return JsonResponse({'success': False}, status=400)

def batch_delete_blocks(request):
    """Delete multiple blocks"""
    if request.method == 'POST' and request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        block_ids = request.POST.getlist('block_ids[]')

        blocks = Block.objects.filter(id__in=block_ids, user=request.user)
        deleted_count = len(blocks)
        blocks.delete()

        return JsonResponse({
            'success': True,
            'deleted_count': deleted_count
        })

    return JsonResponse({'success': False}, status=400)


def build_schedule_context(user, selected_date, blocks):
    activities = Activity.objects.filter(user=user, is_archived=False)
    activity_summary = []
    for activity in activities:
        total_minutes = sum(
            block.end_time_minutes - block.start_time_minutes
            for block in blocks
            if activity in block.activities.all()
        )
        if total_minutes > 0:
            activity_summary.append({
                'name': activity.name,
                'color': activity.color,
                'total_minutes': total_minutes,
            })

    overlap_ids = set()
    overlap_pairs = []
    ordered_blocks = list(blocks)
    for i, block in enumerate(ordered_blocks):
        for other in ordered_blocks[i + 1:]:
            if other.start_time_minutes < block.end_time_minutes:
                overlap_ids.add(block.id)
                overlap_ids.add(other.id)
                overlap_pairs.append((block, other))
            else:
                break

    return {
        'today_activities': activity_summary,
        'prev_date': selected_date - timedelta(days=1),
        'next_date': selected_date + timedelta(days=1),
        'overlap_ids': overlap_ids,
        'overlap_pairs': overlap_pairs,
    }


@require_POST
def move_block(request, pk):
    block = get_object_or_404(Block, id=pk, user=request.user)
    new_start = request.POST.get('start_time_minutes')
    if not new_start:
        return JsonResponse({'success': False}, status=400)
    try:
        new_start_value = int(new_start)
    except ValueError:
        return JsonResponse({'success': False}, status=400)

    duration = block.end_time_minutes - block.start_time_minutes
    new_end = new_start_value + duration
    if new_start_value < 0 or new_end > 1440:
        return JsonResponse({'success': False}, status=400)

    block.start_time_minutes = new_start_value
    block.end_time_minutes = new_end
    block.save()
    return JsonResponse({'success': True})


@require_POST
def insert_gap(request):
    date_str = request.POST.get('date')
    start_minutes = request.POST.get('start_time_minutes')
    delta_minutes = request.POST.get('delta_minutes')

    if not date_str or not start_minutes or not delta_minutes:
        return JsonResponse({'success': False}, status=400)
    try:
        selected_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        start_value = int(start_minutes)
        delta_value = int(delta_minutes)
    except ValueError:
        return JsonResponse({'success': False}, status=400)

    blocks = Block.objects.filter(
        user=request.user,
        date=selected_date,
        start_time_minutes__gte=start_value,
    ).order_by('start_time_minutes')

    for block in blocks:
        block.start_time_minutes += delta_value
        block.end_time_minutes += delta_value
        block.save()

    return JsonResponse({'success': True, 'updated_count': blocks.count()})


def conflicts_view(request, date):
    selected_date = datetime.strptime(date, '%Y-%m-%d').date()
    blocks = Block.objects.filter(user=request.user, date=selected_date).order_by('start_time_minutes')
    context = {
        'selected_date': selected_date,
        'blocks': blocks,
    }
    context.update(build_schedule_context(request.user, selected_date, blocks))
    return render(request, 'schedule/conflicts.html', context)


def api_current_block(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)
    now = timezone.now()
    today = now.date()
    minutes = now.hour * 60 + now.minute
    block = (
        Block.objects.filter(
            user=request.user,
            date=today,
            start_time_minutes__lte=minutes,
            end_time_minutes__gt=minutes,
        )
        .order_by('start_time_minutes')
        .first()
    )
    if not block:
        return JsonResponse({'data': None})
    return JsonResponse(
        {
            'data': {
                'id': block.id,
                'title': block.title or 'Untitled block',
                'start': block.get_start_time(),
                'end': block.get_end_time(),
            }
        }
    )


class BlockLibraryView(LoginRequiredMixin, TemplateView):
    template_name = 'schedule/blocks_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '').strip()
        start_date = self.request.GET.get('start', '').strip()
        end_date = self.request.GET.get('end', '').strip()
        activity_id = self.request.GET.get('activity', '').strip()
        tag_id = self.request.GET.get('tag', '').strip()
        reminders = self.request.GET.get('reminders') == '1'
        sync_status = self.request.GET.get('sync', '').strip()
        hide_ended = self.request.GET.get('hide_ended') == '1'

        blocks = Block.objects.filter(user=self.request.user).select_related('calendar_sync').prefetch_related(
            'activities', 'tags',
        )

        if start_date:
            blocks = blocks.filter(date__gte=start_date)
        if end_date:
            blocks = blocks.filter(date__lte=end_date)
        if activity_id:
            blocks = blocks.filter(activities__id=activity_id)
        if tag_id:
            blocks = blocks.filter(tags__id=tag_id)
        if query:
            blocks = blocks.filter(
                Q(title__icontains=query) |
                Q(notes__icontains=query) |
                Q(activities__name__icontains=query) |
                Q(tags__name__icontains=query)
            )
        if sync_status:
            blocks = blocks.filter(calendar_sync__sync_status=sync_status)

        blocks = blocks.distinct().order_by('-date', 'start_time_minutes')

        if reminders:
            blocks = [block for block in blocks if block.reminder_config]

        if hide_ended:
            now = timezone.now()
            today = now.date()
            now_minutes = now.hour * 60 + now.minute
            filtered = []
            for block in blocks:
                if block.date < today:
                    continue
                if block.date == today and block.end_time_minutes <= now_minutes:
                    continue
                filtered.append(block)
            blocks = filtered

        from activities.models import Activity, Tag
        context['blocks'] = blocks
        context['activities'] = Activity.objects.filter(user=self.request.user, is_archived=False).order_by('name')
        context['tags'] = Tag.objects.filter(user=self.request.user).order_by('name')
        context['filters'] = {
            'q': query,
            'start': start_date,
            'end': end_date,
            'activity': activity_id,
            'tag': tag_id,
            'reminders': reminders,
            'sync': sync_status,
            'hide_ended': hide_ended,
        }
        return context
