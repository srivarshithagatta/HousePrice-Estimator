
from django.core.exceptions import PermissionDenied
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):

    def pre_social_login(self, request, sociallogin):

        if sociallogin.account.provider != 'google':
            return

        extra_data = sociallogin.account.extra_data

        email_verified = extra_data.get('email_verified', False)

        if email_verified is not True:
            raise PermissionDenied(
                "Your Google email address must be verified."
            )

        email = extra_data.get('email', '')

        if not email:
            raise PermissionDenied(
                "Google did not provide an email address."
            )
