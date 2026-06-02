from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SelectField, FloatField, IntegerField, HiddenField, SubmitField
from wtforms.validators import DataRequired, Email, Length, EqualTo, NumberRange, Optional


# ============================================================
# АВТОРИЗАЦИЯ
# ============================================================
class LoginForm(FlaskForm):
    """Форма входа в аккаунт"""
    login = StringField('Логин', validators=[DataRequired(message='Введите логин')])
    password = PasswordField('Пароль', validators=[DataRequired(message='Введите пароль')])
    submit = SubmitField('Войти')


class RegisterForm(FlaskForm):
    """Форма регистрации"""
    email = StringField('Почта', validators=[
        DataRequired(message='Введите почту'),
        Email(message='Некорректный email')
    ])
    password = PasswordField('Пароль', validators=[
        DataRequired(message='Введите пароль'),
        Length(min=6, message='Пароль должен быть минимум 6 символов')
    ])
    confirm_password = PasswordField('Повторите пароль', validators=[
        DataRequired(message='Повторите пароль'),
        EqualTo('password', message='Пароли не совпадают')
    ])
    login = StringField('Логин')  # без валидаторов, заполняется автоматически из email
    submit = SubmitField('Создать')


# ============================================================
# ПРОФИЛЬ
# ============================================================
class SettingsForm(FlaskForm):
    """Форма настроек профиля"""
    name = StringField('Имя', validators=[Optional()])
    email = StringField('Почта', validators=[Optional()])
    login = StringField('Логин', validators=[Optional(), Length(min=3, max=50)])
    password = PasswordField('Новый пароль', validators=[Optional(), Length(min=6, message='Пароль минимум 6 символов')])
    confirm_password = PasswordField('Повторите пароль', validators=[Optional()])
    gender = SelectField('Пол', choices=[
        ('', 'Не выбрано'),
        ('male', 'Мужской'),
        ('female', 'Женский')
    ], validators=[Optional()])
    birth_date = StringField('Дата рождения', validators=[Optional()])
    submit = SubmitField('Сохранить настройки')


# ============================================================
# КОШЕЛЁК
# ============================================================
class WalletForm(FlaskForm):
    """Форма пополнения кошелька"""
    amount = FloatField('Сумма', validators=[
        DataRequired(message='Введите сумму'),
        NumberRange(min=1, message='Минимальная сумма — 1 рубль')
    ])
    submit = SubmitField('Пополнить')


# ============================================================
# ПОДПИСКИ
# ============================================================
class SubscribeForm(FlaskForm):
    """Форма подключения подписки"""
    plan = SelectField('Тариф', choices=[
        ('basic', 'Basic'),
        ('premium', 'Premium'),
        ('family', 'Family')
    ], validators=[DataRequired()])
    devices = IntegerField('Количество устройств', validators=[
        DataRequired(message='Введите количество'),
        NumberRange(min=1, max=10, message='От 1 до 10 устройств')
    ])
    duration = SelectField('Срок', choices=[
        ('1', '1 месяц'),
        ('12', '12 месяцев')
    ])
    submit = SubmitField('Подключить')


# ============================================================
# ИЗБРАННОЕ
# ============================================================
class FavoriteForm(FlaskForm):
    """Форма добавления в избранное"""
    movie_title = StringField('Выберите фильм', validators=[DataRequired()])
    comment = StringField('Комментарий', validators=[Optional()])
    submit = SubmitField('Добавить')