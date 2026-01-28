from django.shortcuts import render
from django.views.generic import TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from allauth.socialaccount.models import SocialAccount
from django.urls import reverse_lazy
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from .models import User, UserSettings
from .forms import UserSettingsForm


class LoginView(TemplateView):
    """Login view - handled by django-allauth"""
    template_name = 'account/login.html'


class LogoutView(TemplateView):
    """Logout view - handled by django-allauth"""
    template_name = 'account/logout.html'


class RegisterView(TemplateView):
    """Register view - handled by django-allauth"""
    template_name = 'account/signup.html'


class ProfileView(LoginRequiredMixin, TemplateView):
    """User profile view"""
    template_name = 'accounts/profile.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user'] = self.request.user
        return context


class SettingsView(LoginRequiredMixin, TemplateView):
    """User settings view"""
    template_name = 'accounts/settings.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        user_settings, created = UserSettings.objects.get_or_create(
            user=self.request.user
        )
        context['settings'] = user_settings
        context['form'] = UserSettingsForm(instance=user_settings)
        return context

    def post(self, request, *args, **kwargs):
        user_settings, created = UserSettings.objects.get_or_create(
            user=request.user
        )
        form = UserSettingsForm(request.POST, instance=user_settings)
        if form.is_valid():
            form.save()
            messages.success(request, 'Settings updated successfully!')
            return self.render_to_response(self.get_context_data(form=form))
        else:
            messages.error(request, 'Please correct the errors below.')
            return self.render_to_response(self.get_context_data(form=form))


@login_required
def auth_status(request):
    social = SocialAccount.objects.filter(user=request.user, provider='google').first()
    return render(
        request,
        'accounts/auth_status.html',
        {
            'social_account': social,
        },
    )
