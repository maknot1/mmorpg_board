from django.contrib import admin, messages
from django.contrib.auth.models import User

from .email_utils import EmailDeliveryError, send_newsletter_email
from .models import Advertisement, Newsletter, Profile, Response


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = (
        'user',
        'email_confirmed',
        'email_confirmed_at',
        'receive_newsletters',
    )
    list_filter = ('email_confirmed', 'receive_newsletters')
    search_fields = ('user__username', 'user__email')


class ResponseInline(admin.TabularInline):
    model = Response
    extra = 0
    readonly_fields = ('author', 'created_at')


@admin.register(Advertisement)
class AdvertisementAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'created_at')
    list_filter = ('category', 'created_at')
    search_fields = ('title', 'content', 'author__username')
    inlines = [ResponseInline]


@admin.register(Response)
class ResponseAdmin(admin.ModelAdmin):
    list_display = ('ad', 'author', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('ad__title', 'author__username', 'text')


@admin.action(description='Отправить выбранные рассылки')
def send_selected_newsletters(modeladmin, request, queryset):
    recipients = list(
        User.objects.filter(
            is_active=True,
            email__isnull=False,
            profile__email_confirmed=True,
            profile__receive_newsletters=True,
        )
        .exclude(email='')
        .values_list('email', flat=True)
        .distinct()
    )

    if not recipients:
        modeladmin.message_user(
            request,
            'Нет подтвержденных пользователей, подписанных на рассылку.',
            level=messages.WARNING,
        )
        return

    sent_count = 0
    for newsletter in queryset:
        try:
            send_newsletter_email(newsletter, recipients)
            newsletter.mark_sent()
            sent_count += 1
        except EmailDeliveryError as exc:
            modeladmin.message_user(
                request,
                f'Не удалось отправить рассылку "{newsletter.subject}": {exc}',
                level=messages.ERROR,
            )

    if sent_count:
        modeladmin.message_user(
            request,
            f'Отправлено рассылок: {sent_count}. Получателей: {len(recipients)}.',
            level=messages.SUCCESS,
        )


@admin.register(Newsletter)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = ('subject', 'created_at', 'sent_at')
    search_fields = ('subject', 'body')
    actions = [send_selected_newsletters]
