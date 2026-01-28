from django import forms
from .models import UserSettings
from activities.models import Activity


def parse_minutes_list(value: str):
    minutes = []
    for part in value.split(','):
        part = part.strip()
        if not part:
            continue
        try:
            minutes.append(max(0, int(part)))
        except ValueError:
            continue
    return minutes


class UserSettingsForm(forms.ModelForm):
    """User settings form"""
    default_activity = forms.ModelChoiceField(
        queryset=Activity.objects.none(),
        required=False,
    )
    default_reminders_minutes = forms.CharField(
        required=False,
        help_text='Comma-separated minutes before start (e.g., 10, 30).',
    )

    class Meta:
        model = UserSettings
        fields = [
            'default_activity',
            'default_reminders_minutes',
            'theme',
            'start_of_day_hour',
            'is_24_hour',
            'show_ended_blocks',
            'auto_apply_defaults',
            'delete_calendar_events',
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = getattr(self.instance, 'user', None)
        if user:
            self.fields['default_activity'].queryset = Activity.objects.filter(
                user=user,
                is_archived=False,
            ).order_by('name')
        default_minutes = self.instance.default_reminders if self.instance else []
        self.fields['default_reminders_minutes'].initial = ', '.join(str(m) for m in default_minutes)

    def clean_default_reminders_minutes(self):
        value = self.cleaned_data.get('default_reminders_minutes', '')
        return parse_minutes_list(value)

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.default_activity = self.cleaned_data.get('default_activity')
        instance.default_reminders = self.cleaned_data.get('default_reminders_minutes', [])
        if commit:
            instance.save()
        return instance
