from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from django.db.models import Q
from django.http import HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .email_utils import (
    EmailDeliveryError,
    regenerate_verification_code,
    send_new_response_email,
    send_response_accepted_email,
    send_verification_email,
)
from .forms import (
    AdvertisementForm,
    EmailVerificationForm,
    ProfileForm,
    RegistrationForm,
    ResendVerificationForm,
    ResponseForm,
    EditorImageUploadForm
)
from .models import Advertisement, Category, Response, UploadedEditorImage


def ad_list(request):
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()

    ads = Advertisement.objects.select_related('author').all()

    if query:
        ads = ads.filter(Q(title__icontains=query) | Q(content__icontains=query))

    if category:
        ads = ads.filter(category=category)

    context = {
        'ads': ads,
        'query': query,
        'selected_category': category,
        'categories': Category.choices,
    }
    return render(request, 'board/ad_list.html', context)


def register_view(request):
    if request.user.is_authenticated:
        return redirect('ad_list')

    if request.method == 'POST':
        form = RegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            try:
                send_verification_email(user)
                messages.success(
                    request,
                    'Регистрация почти завершена. Письмо с кодом отправлено на email.',
                )
            except EmailDeliveryError:
                messages.warning(
                    request,
                    'Аккаунт создан, но письмо отправить не удалось. Проверьте SMTP-настройки и нажмите "Отправить код повторно".',
                )
            return redirect(f"/confirm-email/?email={user.email}")
    else:
        form = RegistrationForm()

    return render(request, 'board/register.html', {'form': form})


def confirm_email_view(request):
    initial_email = request.GET.get('email', '').strip().lower()

    if request.method == 'POST':
        form = EmailVerificationForm(request.POST)
        if form.is_valid():
            email = form.cleaned_data['email'].strip().lower()
            code = form.cleaned_data['code'].strip()

            user = User.objects.filter(email__iexact=email).first()
            if not user:
                messages.error(request, 'Пользователь с таким email не найден.')
            elif user.profile.email_confirmed:
                messages.success(request, 'Email уже подтвержден. Можно войти в аккаунт.')
                return redirect('login')
            elif not user.profile.verification_code:
                messages.error(request, 'Для этого аккаунта нет активного кода. Запросите новый код.')
            elif not user.profile.verification_code_is_valid(
                code,
                settings.EMAIL_CONFIRMATION_EXPIRE_MINUTES,
            ):
                if user.profile.verification_code == code:
                    messages.error(request, 'Срок действия кода истек. Запросите новый код.')
                else:
                    messages.error(request, 'Неверный код подтверждения.')
            else:
                user.is_active = True
                user.save(update_fields=['is_active'])
                user.profile.email_confirmed = True
                user.profile.email_confirmed_at = timezone.now()
                user.profile.verification_code = ''
                user.profile.verification_code_created_at = None
                user.profile.save(
                    update_fields=[
                        'email_confirmed',
                        'email_confirmed_at',
                        'verification_code',
                        'verification_code_created_at',
                    ]
                )
                login(request, user)
                messages.success(request, 'Email подтвержден. Добро пожаловать.')
                return redirect('ad_list')
    else:
        form = EmailVerificationForm(initial={'email': initial_email})

    resend_form = ResendVerificationForm(initial={'email': initial_email})
    return render(
        request,
        'board/confirm_email.html',
        {'form': form, 'resend_form': resend_form},
    )


def resend_verification_code_view(request):
    if request.method != 'POST':
        return redirect('confirm_email')

    form = ResendVerificationForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Укажите корректный email.')
        return redirect('confirm_email')

    email = form.cleaned_data['email'].strip().lower()
    user = User.objects.filter(email__iexact=email).first()

    if not user:
        messages.error(request, 'Пользователь с таким email не найден.')
        return redirect('confirm_email')

    if user.profile.email_confirmed:
        messages.success(request, 'Email уже подтвержден. Можно войти в аккаунт.')
        return redirect('login')

    regenerate_verification_code(user)
    try:
        send_verification_email(user)
        messages.success(request, 'Новый код отправлен на email.')
    except EmailDeliveryError:
        messages.error(
            request,
            'Не удалось отправить письмо. Проверьте SMTP-настройки в .env.',
        )

    return redirect(f'/confirm-email/?email={email}')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST)
        if form.is_valid():
            request.user.profile.receive_newsletters = form.cleaned_data[
                'receive_newsletters'
            ]
            request.user.profile.save(update_fields=['receive_newsletters'])
            messages.success(request, 'Настройки профиля обновлены.')
            return redirect('profile')
    else:
        form = ProfileForm(
            initial={
                'receive_newsletters': request.user.profile.receive_newsletters,
            }
        )

    my_ads = request.user.advertisements.all()
    return render(
        request,
        'board/profile.html',
        {'form': form, 'my_ads': my_ads},
    )


@login_required
def ad_create(request):
    if request.method == 'POST':
        form = AdvertisementForm(request.POST)
        if form.is_valid():
            ad = form.save(commit=False)
            ad.author = request.user
            ad.save()
            messages.success(request, 'Объявление создано.')
            return redirect('ad_detail', pk=ad.pk)
    else:
        form = AdvertisementForm()

    return render(
        request,
        'board/ad_form.html',
        {
            'form': form,
            'page_title': 'Создать объявление',
            'submit_text': 'Создать',
        },
    )


def ad_detail(request, pk):
    ad = get_object_or_404(Advertisement.objects.select_related('author'), pk=pk)
    can_respond = request.user.is_authenticated and request.user != ad.author
    response_form = ResponseForm() if can_respond else None

    context = {
        'ad': ad,
        'can_respond': can_respond,
        'response_form': response_form,
    }
    return render(request, 'board/ad_detail.html', context)


@login_required
def ad_edit(request, pk):
    ad = get_object_or_404(Advertisement, pk=pk)

    if ad.author != request.user:
        return HttpResponseForbidden('Редактировать объявление может только автор.')

    if request.method == 'POST':
        form = AdvertisementForm(request.POST, instance=ad)
        if form.is_valid():
            form.save()
            messages.success(request, 'Объявление обновлено.')
            return redirect('ad_detail', pk=ad.pk)
    else:
        form = AdvertisementForm(instance=ad)

    return render(
        request,
        'board/ad_form.html',
        {
            'form': form,
            'page_title': 'Редактировать объявление',
            'submit_text': 'Сохранить',
        },
    )


@login_required
def ad_delete(request, pk):
    ad = get_object_or_404(Advertisement, pk=pk)

    if ad.author != request.user:
        return HttpResponseForbidden('Удалять объявление может только автор.')

    if request.method == 'POST':
        ad.delete()
        messages.success(request, 'Объявление удалено.')
        return redirect('ad_list')

    return render(request, 'board/confirm_delete.html', {'object': ad, 'type': 'объявление'})


@login_required
def add_response(request, pk):
    ad = get_object_or_404(Advertisement.objects.select_related('author'), pk=pk)

    if ad.author == request.user:
        messages.error(request, 'Нельзя откликаться на собственное объявление.')
        return redirect('ad_detail', pk=pk)

    if request.method != 'POST':
        return redirect('ad_detail', pk=pk)

    form = ResponseForm(request.POST)
    if form.is_valid():
        response = form.save(commit=False)
        response.ad = ad
        response.author = request.user
        response.save()

        try:
            send_new_response_email(response)
            messages.success(request, 'Отклик отправлен, email-уведомление доставлено автору.')
        except EmailDeliveryError:
            messages.warning(request, 'Отклик сохранен, но email-уведомление отправить не удалось.')
    else:
        messages.error(request, 'Не удалось отправить отклик. Проверьте форму.')

    return redirect('ad_detail', pk=pk)


@login_required
def response_dashboard(request):
    user_ads = request.user.advertisements.all()
    selected_ad_id = request.GET.get('ad', '').strip()

    responses = Response.objects.filter(ad__author=request.user).select_related(
        'ad', 'author'
    )

    if selected_ad_id:
        responses = responses.filter(ad_id=selected_ad_id)

    return render(
        request,
        'board/response_dashboard.html',
        {
            'responses': responses,
            'user_ads': user_ads,
            'selected_ad_id': selected_ad_id,
        },
    )


@login_required
def accept_response(request, pk):
    response = get_object_or_404(Response.objects.select_related('ad', 'author'), pk=pk)

    if response.ad.author != request.user:
        return HttpResponseForbidden('Принимать отклики может только автор объявления.')

    if request.method == 'POST':
        response.status = Response.Status.ACCEPTED
        response.save(update_fields=['status'])

        try:
            send_response_accepted_email(response)
            messages.success(request, 'Отклик принят, уведомление отправлено.')
        except EmailDeliveryError:
            messages.warning(request, 'Отклик принят, но email-уведомление отправить не удалось.')
    return redirect('response_dashboard')


@login_required
def delete_response(request, pk):
    response = get_object_or_404(Response.objects.select_related('ad'), pk=pk)

    if response.ad.author != request.user:
        return HttpResponseForbidden('Удалять отклики может только автор объявления.')

    if request.method == 'POST':
        response.delete()
        messages.success(request, 'Отклик удален.')
    return redirect('response_dashboard')

@login_required
@require_POST
def upload_editor_image(request):
    form = EditorImageUploadForm(request.POST, request.FILES)

    if not form.is_valid():
        return JsonResponse(
            {
                "success": False,
                "errors": form.errors.get_json_data(),
            },
            status=400,
        )

    uploaded = UploadedEditorImage.objects.create(
        uploader=request.user,
        image=form.cleaned_data["image"],
    )

    return JsonResponse(
        {
            "success": True,
            "url": uploaded.image.url,
            "name": uploaded.image.name.split("/")[-1],
        }
    )