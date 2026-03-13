from django.contrib.auth.models import User
from django.db import models
from django.utils import timezone
from django.contrib.auth import get_user_model

User = get_user_model()

class Category(models.TextChoices):
    TANKS = 'Танки', 'Танки'
    HEALERS = 'Хилы', 'Хилы'
    DD = 'ДД', 'ДД'
    MERCHANTS = 'Торговцы', 'Торговцы'
    GUILDMASTERS = 'Гилдмастеры', 'Гилдмастеры'
    QUESTGIVERS = 'Квестгиверы', 'Квестгиверы'
    BLACKSMITHS = 'Кузнецы', 'Кузнецы'
    LEATHERWORKERS = 'Кожевники', 'Кожевники'
    POTIONMAKERS = 'Зельевары', 'Зельевары'
    SPELLMASTERS = 'Мастера заклинаний', 'Мастера заклинаний'


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    email_confirmed = models.BooleanField(default=False)
    email_confirmed_at = models.DateTimeField(null=True, blank=True)
    verification_code = models.CharField(max_length=6, blank=True)
    verification_code_created_at = models.DateTimeField(null=True, blank=True)
    receive_newsletters = models.BooleanField(default=True)

    def __str__(self):
        return f'Профиль {self.user.username}'

    def verification_code_is_valid(self, code, expire_minutes=30):
        if not self.verification_code or self.verification_code != code:
            return False
        if not self.verification_code_created_at:
            return False
        age = timezone.now() - self.verification_code_created_at
        return age.total_seconds() <= expire_minutes * 60


class Advertisement(models.Model):
    author = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='advertisements'
    )
    title = models.CharField('Заголовок', max_length=200)
    category = models.CharField(
        'Категория',
        max_length=40,
        choices=Category.choices,
    )
    content = models.TextField(
        'Содержимое',
        help_text='Можно вставлять HTML: изображения, iframe, видео и другой контент.',
    )
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    updated_at = models.DateTimeField('Обновлено', auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Объявление'
        verbose_name_plural = 'Объявления'

    def __str__(self):
        return self.title


class Response(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Ожидает'
        ACCEPTED = 'accepted', 'Принят'

    ad = models.ForeignKey(
        Advertisement, on_delete=models.CASCADE, related_name='responses'
    )
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='responses')
    text = models.TextField('Текст отклика')
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )
    created_at = models.DateTimeField('Создано', auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Отклик'
        verbose_name_plural = 'Отклики'

    def __str__(self):
        return f'Отклик {self.author.username} -> {self.ad.title}'


class Newsletter(models.Model):
    subject = models.CharField('Тема', max_length=200)
    body = models.TextField('Текст')
    created_at = models.DateTimeField('Создано', auto_now_add=True)
    sent_at = models.DateTimeField('Отправлено', null=True, blank=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Рассылка'
        verbose_name_plural = 'Рассылки'

    def mark_sent(self):
        self.sent_at = timezone.now()
        self.save(update_fields=['sent_at'])

    def __str__(self):
        return self.subject

class UploadedEditorImage(models.Model):
    uploader = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="editor_uploaded_images",
    )
    image = models.ImageField(upload_to="editor_uploads/%Y/%m/%d/")
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-uploaded_at"]

    def __str__(self):
        return f"{self.uploader} - {self.image.name}"