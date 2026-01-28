from datetime import datetime

from django.conf import settings
from django.utils import timezone
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from allauth.socialaccount.models import SocialToken
from accounts.models import UserSettings
from schedule.models import CalendarSync


GOOGLE_TOKEN_URI = 'https://oauth2.googleapis.com/token'


def _get_social_token(user):
    return (
        SocialToken.objects.select_related('app', 'account')
        .filter(account__user=user, account__provider='google')
        .first()
    )


def _build_credentials(token: SocialToken):
    scopes = settings.SOCIALACCOUNT_PROVIDERS.get('google', {}).get('SCOPE', [])
    creds = Credentials(
        token=token.token,
        refresh_token=token.token_secret,
        token_uri=GOOGLE_TOKEN_URI,
        client_id=token.app.client_id,
        client_secret=token.app.secret,
        scopes=scopes,
    )
    if token.expires_at:
        creds.expiry = token.expires_at
    return creds


def get_calendar_service(user):
    token = _get_social_token(user)
    if not token:
        return None
    creds = _build_credentials(token)
    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        token.token = creds.token
        token.expires_at = creds.expiry
        token.save(update_fields=['token', 'expires_at'])
    return build('calendar', 'v3', credentials=creds)


def list_calendars(user):
    service = get_calendar_service(user)
    if not service:
        return []
    calendars = service.calendarList().list().execute().get('items', [])
    return calendars


def create_calendar(user, name):
    service = get_calendar_service(user)
    if not service:
        return None
    created = service.calendars().insert(body={'summary': name}).execute()
    return created


def _block_times(block):
    tz = timezone.get_current_timezone()
    start_dt = datetime.combine(block.date, block.start_time_minutes_to_time())
    end_dt = datetime.combine(block.date, block.end_time_minutes_to_time())
    start_dt = timezone.make_aware(start_dt, tz)
    end_dt = timezone.make_aware(end_dt, tz)
    return start_dt, end_dt, tz


def build_event_payload(block):
    start_dt, end_dt, tz = _block_times(block)
    activity_names = ', '.join(a.name for a in block.activities.all())
    tag_names = ', '.join(t.name for t in block.tags.all())
    description_parts = []
    if activity_names:
        description_parts.append(f'Activities: {activity_names}')
    if tag_names:
        description_parts.append(f'Tags: {tag_names}')
    if block.notes:
        description_parts.append(f'Notes: {block.notes}')
    description = '\n'.join(description_parts) if description_parts else None

    event = {
        'summary': block.title or activity_names or 'Time block',
        'description': description,
        'start': {
            'dateTime': start_dt.isoformat(),
            'timeZone': tz.key,
        },
        'end': {
            'dateTime': end_dt.isoformat(),
            'timeZone': tz.key,
        },
    }

    overrides = []
    for item in block.reminder_config or []:
        if not item.get('is_enabled'):
            continue
        offset = item.get('offset_minutes')
        if isinstance(offset, int) and offset < 0:
            overrides.append(
                {
                    'method': item.get('method', 'popup'),
                    'minutes': abs(offset),
                }
            )

    if overrides:
        event['reminders'] = {'useDefault': False, 'overrides': overrides}
    return event


def sync_block(block, operation='update'):
    service = get_calendar_service(block.user)
    if not service:
        return None

    settings_obj, _ = UserSettings.objects.get_or_create(user=block.user)
    calendar_id = settings_obj.default_calendar_id or 'primary'
    sync, _ = CalendarSync.objects.get_or_create(
        block=block,
        defaults={
            'calendar_id': calendar_id,
            'sync_status': 'pending',
        },
    )
    sync.calendar_id = calendar_id
    sync.sync_status = 'pending'
    sync.save()

    try:
        if operation == 'delete':
            if sync.event_id:
                service.events().delete(calendarId=calendar_id, eventId=sync.event_id).execute()
            sync.is_synced = False
            sync.sync_status = 'success'
            sync.sync_error = None
            sync.last_synced_at = timezone.now()
            sync.save()
            return sync

        payload = build_event_payload(block)
        if sync.event_id:
            event = (
                service.events()
                .patch(calendarId=calendar_id, eventId=sync.event_id, body=payload)
                .execute()
            )
        else:
            event = service.events().insert(calendarId=calendar_id, body=payload).execute()
            sync.event_id = event.get('id')
            sync.event_html_link = event.get('htmlLink')
        sync.is_synced = True
        sync.sync_status = 'success'
        sync.sync_error = None
        sync.last_synced_at = timezone.now()
        sync.save()
        return sync
    except Exception as exc:  # noqa: BLE001
        sync.sync_status = 'error'
        sync.sync_error = str(exc)
        sync.save()
        return sync
