from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import TemplateView

from accounts.models import UserSettings
from schedule.models import Block
from .models import GoogleAuth, SyncQueue
from .services import create_calendar, list_calendars, sync_block


class CalendarSettingsView(LoginRequiredMixin, TemplateView):
    template_name = 'calendar_sync/settings.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        settings, _ = UserSettings.objects.get_or_create(user=self.request.user)
        context['settings'] = settings
        context['has_google_auth'] = GoogleAuth.objects.filter(user=self.request.user).exists()
        context['calendars'] = list_calendars(self.request.user)
        return context

    def post(self, request, *args, **kwargs):
        settings, _ = UserSettings.objects.get_or_create(user=request.user)
        create_name = request.POST.get('create_calendar_name', '').strip()
        if create_name:
            created = create_calendar(request.user, create_name)
            if created:
                settings.default_calendar_id = created.get('id')
                messages.success(request, f'Calendar "{created.get("summary")}" created.')
        else:
            settings.default_calendar_id = request.POST.get('default_calendar_id', '').strip() or None
        settings.delete_calendar_events = request.POST.get('delete_calendar_events') == 'on'
        settings.save()
        messages.success(request, 'Calendar settings updated.')
        return redirect('calendar_sync:calendar_settings')


class SyncStatusView(LoginRequiredMixin, TemplateView):
    template_name = 'calendar_sync/sync_status.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user = self.request.user
        settings, _ = UserSettings.objects.get_or_create(user=user)
        has_google_auth = GoogleAuth.objects.filter(user=user).exists()

        recent_blocks = (
            Block.objects.filter(user=user)
            .select_related('calendar_sync')
            .order_by('-date', '-start_time_minutes')[:20]
        )
        pending_syncs = SyncQueue.objects.filter(user=user, is_processed=False).count()

        context.update(
            {
                'settings': settings,
                'has_google_auth': has_google_auth,
                'pending_syncs': pending_syncs,
                'recent_blocks': recent_blocks,
            }
        )
        return context


@login_required
def connect_google(request):
    return redirect('/accounts/google/login/')


@login_required
def disconnect_google(request):
    GoogleAuth.objects.filter(user=request.user).delete()
    messages.success(request, 'Google Calendar disconnected.')
    return redirect('calendar_sync:sync_status')


@login_required
def google_callback(request):
    return redirect('calendar_sync:sync_status')



@require_POST
@login_required
def sync_today(request):
    user = request.user
    settings, _ = UserSettings.objects.get_or_create(user=user)
    target_date = date.today()
    blocks = Block.objects.filter(user=user, date=target_date)

    for block in blocks:
        SyncQueue.objects.get_or_create(user=user, block=block, operation='update')
        sync_block(block, operation='update')

    messages.success(request, f'Synced {blocks.count()} blocks for today.')
    return redirect('calendar_sync:sync_status')


@require_POST
@login_required
def sync_range(request):
    user = request.user
    settings, _ = UserSettings.objects.get_or_create(user=user)
    start = request.POST.get('start')
    end = request.POST.get('end')
    try:
        start_date = date.fromisoformat(start)
        end_date = date.fromisoformat(end)
    except (TypeError, ValueError):
        messages.error(request, 'Invalid date range.')
        return redirect('calendar_sync:sync_status')

    if end_date < start_date:
        start_date, end_date = end_date, start_date

    blocks = Block.objects.filter(user=user, date__gte=start_date, date__lte=end_date)
    for block in blocks:
        SyncQueue.objects.get_or_create(user=user, block=block, operation='update')
        sync_block(block, operation='update')

    messages.success(request, f'Synced {blocks.count()} blocks in range.')
    return redirect('calendar_sync:sync_status')
