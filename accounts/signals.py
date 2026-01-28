from allauth.socialaccount.signals import social_account_added, social_account_updated
from django.dispatch import receiver


def _sync_google_fields(user, sociallogin):
    account = sociallogin.account
    if account.provider != 'google':
        return
    user.google_id = account.uid
    avatar = (sociallogin.account.extra_data or {}).get('picture')
    if avatar:
        user.avatar_url = avatar
    user.save(update_fields=['google_id', 'avatar_url', 'updated_at'])


@receiver(social_account_added)
def handle_social_added(request, sociallogin, **kwargs):
    _sync_google_fields(sociallogin.user, sociallogin)


@receiver(social_account_updated)
def handle_social_updated(request, sociallogin, **kwargs):
    _sync_google_fields(sociallogin.user, sociallogin)

