from datetime import date, timedelta

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Prefetch
from django.http import JsonResponse
from django.utils import timezone
from django.views.generic import TemplateView

from activities.models import Activity
from schedule.models import Block
from .models import TimeTrackingSession


def block_duration_minutes(block: Block) -> int:
    return max(0, block.end_time_minutes - block.start_time_minutes)


def parse_period_params(request):
    period = request.GET.get('period', 'month')
    today = timezone.now().date()

    if period == 'day':
        start = end = today
    elif period == 'week':
        start = today - timedelta(days=today.weekday())
        end = start + timedelta(days=6)
    elif period == 'custom':
        start_str = request.GET.get('start')
        end_str = request.GET.get('end')
        try:
            start = date.fromisoformat(start_str) if start_str else today - timedelta(days=29)
            end = date.fromisoformat(end_str) if end_str else today
        except ValueError:
            start = today - timedelta(days=29)
            end = today
        if end < start:
            start, end = end, start
    else:
        start = today - timedelta(days=29)
        end = today
        period = 'month'

    return period, start, end, today


class StatisticsView(LoginRequiredMixin, TemplateView):
    template_name = 'stats/statistics.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        period, start_date, end_date, today = parse_period_params(self.request)

        blocks = (
            Block.objects.filter(user=user, date__gte=start_date, date__lte=end_date)
            .prefetch_related(
                Prefetch('activities', queryset=Activity.objects.filter(user=user, is_archived=False))
            )
            .prefetch_related('tags')
            .order_by('date', 'start_time_minutes')
        )

        activity_totals = {}
        total_minutes = 0
        for block in blocks:
            duration = block_duration_minutes(block)
            total_minutes += duration
            for activity in block.activities.all():
                activity_totals.setdefault(
                    activity.id,
                    {
                        'name': activity.name,
                        'color': activity.color,
                        'minutes': 0,
                    },
                )
                activity_totals[activity.id]['minutes'] += duration

        activity_stats = [
            {
                'name': item['name'],
                'color': item['color'],
                'total_minutes': item['minutes'],
                'total_hours': round(item['minutes'] / 60, 1),
            }
            for item in activity_totals.values()
            if item['minutes'] > 0
        ]
        activity_stats.sort(key=lambda x: x['total_minutes'], reverse=True)

        days = []
        cursor = start_date
        blocks_by_day = {}
        for block in blocks:
            blocks_by_day.setdefault(block.date, []).append(block)
        while cursor <= end_date:
            day_blocks = blocks_by_day.get(cursor, [])
            minutes = sum(block_duration_minutes(b) for b in day_blocks)
            days.append(
                {
                    'date': cursor,
                    'label': cursor.strftime('%b %d'),
                    'total_minutes': minutes,
                    'total_hours': round(minutes / 60, 1),
                    'block_count': len(day_blocks),
                }
            )
            cursor += timedelta(days=1)

        context.update(
            {
                'period': period,
                'start_date': start_date,
                'end_date': end_date,
                'activity_stats': activity_stats,
                'daily_stats': days,
                'total_blocks': sum(day['block_count'] for day in days),
                'total_tracked_hours': round(total_minutes / 60, 1),
                'overlap_policy': 'simple',
                'today': today,
            }
        )
        return context


class TimeTrackingView(LoginRequiredMixin, TemplateView):
    template_name = 'stats/time_tracking.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        context['active_session'] = TimeTrackingSession.objects.filter(user=user, is_active=True).first()
        context['recent_sessions'] = TimeTrackingSession.objects.filter(user=user, is_active=False).order_by(
            '-start_timestamp'
        )[:10]
        context['activities'] = Activity.objects.filter(user=user, is_archived=False).order_by('name')
        return context


def api_activity_breakdown(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)

    period, start_date, end_date, _ = parse_period_params(request)
    user = request.user
    blocks = Block.objects.filter(user=user, date__gte=start_date, date__lte=end_date).prefetch_related(
        'activities'
    )

    totals = {}
    for block in blocks:
        duration = block_duration_minutes(block)
        for activity in block.activities.all():
            totals.setdefault(activity.id, {'name': activity.name, 'color': activity.color, 'value': 0})
            totals[activity.id]['value'] += duration

    data = [item for item in totals.values() if item['value'] > 0]
    data.sort(key=lambda x: x['value'], reverse=True)
    return JsonResponse({'period': period, 'data': data})


def api_daily_stats(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Authentication required'}, status=401)

    _, start_date, end_date, _ = parse_period_params(request)
    user = request.user
    blocks = Block.objects.filter(user=user, date__gte=start_date, date__lte=end_date)

    blocks_by_day = {}
    for block in blocks:
        blocks_by_day.setdefault(block.date, []).append(block)

    daily = []
    cursor = start_date
    while cursor <= end_date:
        day_blocks = blocks_by_day.get(cursor, [])
        minutes = sum(block_duration_minutes(b) for b in day_blocks)
        daily.append({'date': cursor.strftime('%Y-%m-%d'), 'value': minutes})
        cursor += timedelta(days=1)

    return JsonResponse({'data': daily})

