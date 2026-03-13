import random

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.utils.safestring import mark_safe


class EmailDeliveryError(Exception):
    pass


def build_absolute_url(path):
    return f'{settings.SITE_URL}{path}'


def send_templated_email(subject, recipient_list, template_base, context):
    html_body = render_to_string(f'emails/{template_base}.html', context)
    text_body = render_to_string(f'emails/{template_base}.txt', context)

    message = EmailMultiAlternatives(
        subject=subject,
        body=text_body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipient_list,
    )
    message.attach_alternative(html_body, 'text/html')

    try:
        message.send(fail_silently=False)
    except Exception as exc:
        raise EmailDeliveryError(str(exc)) from exc


def regenerate_verification_code(user):
    user.profile.verification_code = f'{random.randint(100000, 999999)}'
    user.profile.verification_code_created_at = timezone.now()
    user.profile.save(update_fields=['verification_code', 'verification_code_created_at'])
    return user.profile.verification_code


def send_verification_email(user):
    if not user.profile.verification_code:
        regenerate_verification_code(user)

    context = {
        'site_name': settings.SITE_NAME,
        'username': user.username,
        'email': user.email,
        'code': user.profile.verification_code,
        'expire_minutes': settings.EMAIL_CONFIRMATION_EXPIRE_MINUTES,
        'confirm_url': build_absolute_url(
            reverse('confirm_email') + f'?email={user.email}'
        ),
    }
    send_templated_email(
        subject='Подтверждение регистрации',
        recipient_list=[user.email],
        template_base='verification_code',
        context=context,
    )


def send_new_response_email(response):
    ad = response.ad
    context = {
        'site_name': settings.SITE_NAME,
        'username': ad.author.username,
        'ad_title': ad.title,
        'response_author': response.author.username,
        'response_text': response.text,
        'dashboard_url': build_absolute_url(reverse('response_dashboard')),
        'ad_url': build_absolute_url(reverse('ad_detail', args=[ad.pk])),
    }
    send_templated_email(
        subject=f'Новый отклик на объявление: {ad.title}',
        recipient_list=[ad.author.email],
        template_base='new_response',
        context=context,
    )


def send_response_accepted_email(response):
    context = {
        'site_name': settings.SITE_NAME,
        'username': response.author.username,
        'ad_title': response.ad.title,
        'ad_author': response.ad.author.username,
        'ad_url': build_absolute_url(reverse('ad_detail', args=[response.ad.pk])),
    }
    send_templated_email(
        subject=f'Ваш отклик принят: {response.ad.title}',
        recipient_list=[response.author.email],
        template_base='response_accepted',
        context=context,
    )


def send_newsletter_email(newsletter, recipients):
    context = {
        'site_name': settings.SITE_NAME,
        'subject': newsletter.subject,
        'body_html': mark_safe(newsletter.body.replace('\n', '<br>')),
        'body_text': newsletter.body,
    }
    send_templated_email(
        subject=newsletter.subject,
        recipient_list=recipients,
        template_base='newsletter',
        context=context,
    )
