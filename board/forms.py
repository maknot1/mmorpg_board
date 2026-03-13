import random

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.contrib.auth.models import User
from django.utils import timezone

from .models import Advertisement, Category, Response


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label='Email', required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('Пользователь с таким email уже существует.')
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email'].strip().lower()
        user.is_active = False
        if commit:
            user.save()
            user.profile.verification_code = f'{random.randint(100000, 999999)}'
            user.profile.verification_code_created_at = timezone.now()
            user.profile.save(update_fields=['verification_code', 'verification_code_created_at'])
        return user


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Логин или username')
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)


class EmailVerificationForm(forms.Form):
    email = forms.EmailField(label='Email')
    code = forms.CharField(label='Код подтверждения', max_length=6)


class ResendVerificationForm(forms.Form):
    email = forms.EmailField(label='Email')


class AdvertisementForm(forms.ModelForm):
    class Meta:
        model = Advertisement
        fields = ["title", "category", "content"]
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "Например: Ищу хилла в рейд"}),
            "content": forms.Textarea(attrs={"id": "id_content"}),
        }
class EditorImageUploadForm(forms.Form):
    image = forms.ImageField()

    def clean_image(self):
        image = self.cleaned_data["image"]

        allowed_types = {
            "image/jpeg",
            "image/png",
            "image/webp",
            "image/gif",
        }

        content_type = getattr(image, "content_type", None)
        if content_type not in allowed_types:
            raise forms.ValidationError("Можно загружать только JPG, PNG, WEBP или GIF.")

        if image.size > 5 * 1024 * 1024:
            raise forms.ValidationError("Размер изображения не должен превышать 5 МБ.")

        return image

class ResponseForm(forms.ModelForm):
    class Meta:
        model = Response
        fields = ('text',)
        widgets = {
            'text': forms.Textarea(
                attrs={'rows': 6, 'placeholder': 'Напишите ваш отклик...'}
            )
        }


class ProfileForm(forms.Form):
    receive_newsletters = forms.BooleanField(
        label='Получать новостные рассылки',
        required=False,
    )
