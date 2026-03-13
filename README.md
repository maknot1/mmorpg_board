# MMORPG Fan Board - Django

Django-проект для доски объявлений фанатского MMORPG-сервера.

## Что улучшено

- реальная отправка писем через SMTP
- `.env` для настройки почты без правки `settings.py`
- красивые HTML-письма + текстовая версия
- повторная отправка кода подтверждения
- срок жизни кода подтверждения - 30 минут
- фиксация даты подтверждения email
- уведомления по email для откликов и принятия отклика
- HTML-рассылка из Django admin

## Что реализовано

- регистрация по email
- подтверждение регистрации кодом из письма
- вход и выход
- создание, редактирование и удаление объявлений
- обязательная категория объявления
- отклики на объявления
- email-уведомление автору объявления о новом отклике
- кабинет автора с фильтрацией откликов по своим объявлениям
- принятие и удаление откликов
- email пользователю при принятии его отклика
- подписка на новостные рассылки
- модель Newsletter и отправка рассылки из Django admin

## Быстрый запуск

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Как включить настоящие письма

1. Откройте файл `.env`
2. Заполните SMTP-поля:
   - `EMAIL_HOST`
   - `EMAIL_PORT`
   - `EMAIL_HOST_USER`
   - `EMAIL_HOST_PASSWORD`
   - `EMAIL_USE_TLS` или `EMAIL_USE_SSL`
3. Укажите правильный `DEFAULT_FROM_EMAIL`
4. Перезапустите сервер

Пока `EMAIL_HOST` пустой, Django будет печатать письма в консоль.
Как только `EMAIL_HOST` задан, проект переключится на SMTP.

## Пример для Gmail

В `.env.example` уже лежит пример конфигурации.
Для Gmail обычно используется пароль приложения, а не обычный пароль от аккаунта.

## Миграции

Если вы уже запускали старую версию проекта и база уже создана, выполните:

```bash
python manage.py makemigrations
python manage.py migrate
```

Если это новая база, достаточно:

```bash
python manage.py migrate
```

## Админка и рассылка

1. Зайдите в `/admin/`
2. Создайте Newsletter
3. Выделите нужную рассылку
4. Запустите admin action `Отправить выбранные рассылки`

## Важная заметка

Содержимое объявления хранится как HTML, чтобы можно было вставлять изображения, встроенное видео и другой контент.
Для production-версии это обязательно нужно санитизировать, например через bleach, django-ckeditor + whitelist или другой безопасный редактор.

## Структура

- `board/models.py` - модели
- `board/forms.py` - формы
- `board/views.py` - логика
- `board/email_utils.py` - отправка писем
- `board/admin.py` - админка и рассылки
- `board/templates/` - HTML-шаблоны
- `.env.example` - пример SMTP-настроек
