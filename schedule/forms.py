from django import forms
from .models import Block
from activities.models import Activity, Tag
from accounts.models import UserSettings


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


def build_reminder_config(minutes_list):
    config = []
    for minutes in minutes_list:
        # Store as minutes before start for later Google Calendar mapping.
        config.append(
            {
                'type': 'minutes_before_start',
                'offset_minutes': -minutes,
                'method': 'popup',
                'is_enabled': True,
            }
        )
    return config

class BlockForm(forms.ModelForm):
    """Form for creating/editing blocks"""
    activities = forms.ModelChoiceField(
        queryset=Activity.objects.none(),
        required=True,
        empty_label="Select an activity",
        widget=forms.Select,
    )
    tags = forms.ModelChoiceField(
        queryset=Tag.objects.none(),
        required=False,
        empty_label="No tag",
        widget=forms.Select,
    )
    start_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        required=True
    )
    end_time = forms.TimeField(
        widget=forms.TimeInput(attrs={'type': 'time'}),
        required=True
    )
    reminder_minutes = forms.CharField(
        required=False,
        help_text='Comma-separated minutes before start (e.g., 10, 30).',
    )

    class Meta:
        model = Block
        fields = ['date', 'title', 'notes', 'location', 'activities', 'tags']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'title': forms.TextInput(),
            'notes': forms.Textarea(attrs={'rows': 3}),
            'location': forms.TextInput(),
        }

    def __init__(self, user, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.settings, _ = UserSettings.objects.get_or_create(user=user)
        self.fields['activities'].queryset = Activity.objects.filter(
            user=user, is_archived=False
        )
        self.fields['tags'].queryset = Tag.objects.filter(user=user)

        # Set initial times if editing
        if self.instance and self.instance.pk:
            self.fields['start_time'].initial = self.instance.get_start_time()
            self.fields['end_time'].initial = self.instance.get_end_time()
            current_activity = self.instance.activities.first()
            current_tag = self.instance.tags.first()
            if current_activity:
                self.fields['activities'].initial = current_activity.id
            if current_tag:
                self.fields['tags'].initial = current_tag.id
            existing = []
            for item in self.instance.reminder_config or []:
                offset = item.get('offset_minutes')
                if isinstance(offset, int) and offset < 0:
                    existing.append(str(abs(offset)))
            self.fields['reminder_minutes'].initial = ', '.join(existing)
        else:
            if self.settings.auto_apply_defaults and self.settings.default_reminders:
                self.fields['reminder_minutes'].initial = ', '.join(
                    str(m) for m in self.settings.default_reminders
                )
        if self.settings.default_activity:
            self.fields['activities'].initial = self.settings.default_activity.id

    def clean(self):
        cleaned_data = super().clean()
        start_time = cleaned_data.get('start_time')
        end_time = cleaned_data.get('end_time')

        if start_time and end_time:
            if end_time <= start_time:
                raise forms.ValidationError("End time must be after start time")

        return cleaned_data

    def clean_reminder_minutes(self):
        value = self.cleaned_data.get('reminder_minutes', '')
        return parse_minutes_list(value)

    def save(self, commit=True):
        instance = super().save(commit=False)

        # Convert times to minutes
        start_time = self.cleaned_data['start_time']
        end_time = self.cleaned_data['end_time']

        instance.start_time_minutes = (
            start_time.hour * 60 + start_time.minute
        )
        instance.end_time_minutes = (
            end_time.hour * 60 + end_time.minute
        )

        reminder_minutes = self.cleaned_data.get('reminder_minutes', [])
        if reminder_minutes:
            instance.reminder_config = build_reminder_config(reminder_minutes)
        elif not instance.reminder_config and self.settings.auto_apply_defaults:
            instance.reminder_config = build_reminder_config(self.settings.default_reminders)

        if commit:
            instance.save()
            activity = self.cleaned_data.get('activities')
            tag = self.cleaned_data.get('tags')
            if activity:
                instance.activities.set([activity])
            else:
                instance.activities.clear()
            if tag:
                instance.tags.set([tag])
            else:
                instance.tags.clear()

        return instance
