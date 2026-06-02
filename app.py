from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from flask_login import LoginManager, current_user, login_user, logout_user, login_required
from models import storage, User, Sub, Wallet, Review, Favorite, Device, get_user_by_id, get_user_by_login, get_wallet, get_user_subs, get_user_reviews, get_all_reviews, get_review_by_id, get_user_favorites, get_favorite_by_id, get_user_devices, get_device_by_id
from forms import LoginForm, RegisterForm, SettingsForm, WalletForm, SubscribeForm
from functools import wraps
from datetime import datetime


# ============================================================
# ИНИЦИАЛИЗАЦИЯ ПРИЛОЖЕНИЯ
# ============================================================
app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-cinema-2024'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Пожалуйста, войдите в систему'


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================
def login_required_for_page(f):
    """Декоратор: требует авторизацию для страниц"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Пожалуйста, войдите в систему', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@login_manager.user_loader
def load_user(user_id):
    """Загрузка пользователя по ID для Flask-Login"""
    return get_user_by_id(int(user_id))


# ============================================================
# СТАТИЧЕСКИЕ ФАЙЛЫ
# ============================================================
@app.route('/static/video/<path:filename>')
def video(filename):
    """Отдача видеофайлов из static/video/"""
    return send_from_directory('static/video', filename)


# ============================================================
# ГЛАВНАЯ СТРАНИЦА
# ============================================================
@app.route('/')
def index():
    """Главная страница с тремя фреймами-слайдерами"""
    return render_template('index.html')


# ============================================================
# АВТОРИЗАЦИЯ: РЕГИСТРАЦИЯ / ВХОД / ВЫХОД
# ============================================================
@app.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрация нового пользователя"""
    if current_user.is_authenticated:
        return redirect(url_for('profile'))

    if request.method == 'POST':
        session.pop('_flashes', None)
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()
        confirm = request.form.get('confirm_password', '').strip()
        login = email.split('@')[0] if '@' in email else email

        # Валидация
        errors = []
        if not email or '@' not in email:
            errors.append('Введите корректный email')
        if not password or len(password) < 6:
            errors.append('Пароль должен быть минимум 6 символов')
        if password != confirm:
            errors.append('Пароли не совпадают')
        if get_user_by_login(login):
            errors.append('Пользователь с таким логином уже существует')

        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('register.html', form=RegisterForm())

        # Создание пользователя и кошелька
        uid = storage.next_uid
        user = User(id=uid, login=login, password=password, email=email)
        wallet = Wallet(user_id=uid)
        storage.users[uid] = user.to_dict()
        storage.wallets[uid] = wallet.to_dict()
        storage.next_uid = uid + 1
        storage.save()
        flash('Регистрация успешна! Теперь войдите.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=RegisterForm())


@app.route('/login', methods=['GET', 'POST'])
def login():
    """Вход в аккаунт"""
    if current_user.is_authenticated:
        return redirect(url_for('profile'))

    if request.method == 'POST':
        session.pop('_flashes', None)
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        login = email.split('@')[0] if '@' in email else email
        user = get_user_by_login(login)

        if user and user.password == password:
            login_user(user)
            flash(f'Добро пожаловать, {user.login}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Неверный логин или пароль', 'error')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    """Выход из аккаунта"""
    logout_user()
    flash('Вы вышли из системы', 'info')
    return redirect(url_for('index'))


# ============================================================
# ПРОФИЛЬ И НАСТРОЙКИ
# ============================================================
@app.route('/profile')
@login_required
def profile():
    """Страница профиля"""
    wallet = get_wallet(current_user.id)
    return render_template('profile.html', wallet=wallet)


@app.route('/profile/settings', methods=['GET', 'POST'])
@login_required
def settings():
    """Настройки профиля"""
    form = SettingsForm(obj=current_user)

    if form.validate_on_submit():
        # Проверка формата почты
        if form.email.data and '@' not in form.email.data:
            flash('Введите корректный email!', 'error')
            return render_template('settings.html', form=form)

        # Проверка паролей
        if form.password.data and form.password.data != form.confirm_password.data:
            flash('Пароли не совпадают!', 'error')
            return render_template('settings.html', form=form)
        # Проверка даты рождения (формат ДД.ММ.ГГГГ)
        if form.birth_date.data:
            try:
                # Очищаем от пробелов
                date_str = form.birth_date.data.strip()
                parts = date_str.split('.')

                if len(parts) != 3:
                    flash('Введите дату в формате ДД.ММ.ГГГГ!', 'error')
                    return render_template('settings.html', form=form)

                day, month, year = int(parts[0]), int(parts[1]), int(parts[2])

                if month < 1 or month > 12:
                    flash('Неверный месяц (1-12)!', 'error')
                    return render_template('settings.html', form=form)

                days_in_month = [31, 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28, 31, 30, 31,
                                 30, 31, 31, 30, 31, 30, 31]
                if day < 1 or day > days_in_month[month - 1]:
                    flash('Неверный день!', 'error')
                    return render_template('settings.html', form=form)

                birth_date = datetime(year, month, day)
                if birth_date > datetime.now():
                    flash('Дата рождения не может быть в будущем!', 'error')
                    return render_template('settings.html', form=form)

            except (ValueError, IndexError):
                flash('Введите корректную дату!', 'error')
                return render_template('settings.html', form=form)

        # Сохранение данных
        current_user.name = form.name.data
        current_user.email = form.email.data
        current_user.login = form.login.data
        if form.password.data:
            current_user.password = form.password.data
        current_user.gender = form.gender.data
        current_user.birth_date = form.birth_date.data
        storage.users[current_user.id] = current_user.to_dict()
        storage.save()
        flash('Настройки сохранены!', 'success')
        return redirect(url_for('profile'))
    return render_template('settings.html', form=form)


# ============================================================
# КОШЕЛЁК
# ============================================================
@app.route('/wallet', methods=['GET', 'POST'])
@login_required
def wallet():
    """Кошелёк: пополнение баланса"""
    form = WalletForm()
    wallet = get_wallet(current_user.id)

    if form.validate_on_submit():
        card_number = request.form.get('card_number', '').replace(' ', '')
        expiry = request.form.get('expiry', '')
        cvv = request.form.get('cvv', '')
        amount = form.amount.data

        # Проверка номера карты (16 цифр)
        if not card_number or len(card_number) != 16 or not card_number.isdigit():
            flash('Введите корректный номер карты (16 цифр)!', 'error')
            return redirect(url_for('wallet'))

        # Проверка срока действия (ММ/ГГ)
        if not expiry or len(expiry) != 5 or '/' not in expiry:
            flash('Введите срок действия в формате ММ/ГГ!', 'error')
            return redirect(url_for('wallet'))

        parts = expiry.split('/')
        if len(parts) != 2 or not parts[0].isdigit() or not parts[1].isdigit():
            flash('Неверный формат срока действия!', 'error')
            return redirect(url_for('wallet'))

        month = int(parts[0])
        year = int('20' + parts[1])

        if month < 1 or month > 12:
            flash('Неверный месяц!', 'error')
            return redirect(url_for('wallet'))

        now = datetime.now()
        expiry_date = datetime(year, month, 1)
        if expiry_date < now:
            flash('Срок действия карты истёк!', 'error')
            return redirect(url_for('wallet'))

        # Проверка CVV (3 цифры)
        if not cvv or len(cvv) != 3 or not cvv.isdigit():
            flash('Введите корректный CVV (3 цифры)!', 'error')
            return redirect(url_for('wallet'))

        # Пополнение
        if wallet.add(amount):
            storage.wallets[current_user.id] = wallet.to_dict()
            storage.save()
            flash(f'Баланс пополнен на {amount:.2f} руб.', 'success')
        else:
            flash('Минимальная сумма пополнения — 1 рубль', 'error')
        return redirect(url_for('wallet'))

    return render_template('wallet.html', form=form, wallet=wallet)


# ============================================================
# ПОДПИСКИ
# ============================================================
@app.route('/subscribe', methods=['GET', 'POST'])
@login_required
def subscribe():
    """Подписки: выбор и подключение тарифа"""
    form = SubscribeForm()
    subs = get_user_subs(current_user.id)
    show_plans = False

    if request.method == 'POST':
        plan = request.form.get('plan', 'basic')
        duration = int(request.form.get('duration', 1))
        devices = int(request.form.get('devices', 1))

        wallet = get_wallet(current_user.id)
        sid = storage.next_sid

        sub = Sub(
            id=sid,
            user_id=current_user.id,
            plan=plan,
            devices=devices,
            duration=duration
        )

        total_price = sub.price * duration

        if wallet.pay(total_price):
            sub.price = total_price
            storage.subs[sid] = sub.to_dict()
            storage.wallets[current_user.id] = wallet.to_dict()
            storage.next_sid = sid + 1
            storage.save()
            flash(f'Подписка "{plan}" оформлена! Списано {total_price:.2f} руб.', 'success')
        else:
            flash(f'Недостаточно средств. Нужно {total_price:.2f} руб., на балансе {wallet.balance:.2f} руб.', 'error')
        return redirect(url_for('subscribe'))

    return render_template('subscribe.html', form=form, subs=subs, show_plans=show_plans, prices=Sub.PRICES)


@app.route('/subscribe/<int:sub_id>/cancel')
@login_required
def cancel_subscription(sub_id):
    """Отмена подписки с возвратом средств"""
    sub_data = storage.subs.get(sub_id)
    if not sub_data or sub_data['user_id'] != current_user.id:
        flash('Подписка не найдена', 'error')
        return redirect(url_for('subscribe'))

    sub = Sub.from_dict(sub_data)
    wallet = get_wallet(current_user.id)
    wallet.add(sub.price)

    del storage.subs[sub_id]
    storage.wallets[current_user.id] = wallet.to_dict()
    storage.save()

    flash(f'Подписка отменена. Возвращено {sub.price:.2f} руб.', 'success')
    return redirect(url_for('subscribe'))


# ============================================================
# ИЗБРАННОЕ
# ============================================================
@app.route('/favorites')
@login_required
def favorites():
    """Список избранного"""
    user_favorites = get_user_favorites(current_user.id)
    movie = request.args.get('movie', '')
    return render_template('favorites.html', favorites=user_favorites, edit_mode=False, preselected_movie=movie)


@app.route('/favorites/add', methods=['GET', 'POST'])
@login_required
def add_favorite():
    """Добавление в избранное"""
    if request.method == 'POST':
        movie = request.form.get('movie', '')

        # Проверка на дубликат
        existing = get_user_favorites(current_user.id)
        for fav in existing:
            if fav.movie == movie:
                flash('Это произведение уже в избранном!', 'error')
                return redirect(url_for('favorites'))

        fid = storage.next_fid
        fav = Favorite(
            id=fid,
            user_id=current_user.id,
            movie=movie,
            comment=request.form.get('comment', '')
        )
        storage.favorites[fid] = fav.to_dict()
        storage.next_fid = fid + 1
        storage.save()
        flash('Добавлено в избранное!', 'success')
        return redirect(url_for('favorites'))

    # GET — показать форму с предвыбранным фильмом
    movie = request.args.get('movie', '')
    user_favorites = get_user_favorites(current_user.id)
    return render_template('favorites.html', favorites=user_favorites, edit_mode=True, preselected_movie=movie)


@app.route('/favorites/<int:fav_id>/delete')
@login_required
def delete_favorite(fav_id):
    """Удаление из избранного"""
    fav = get_favorite_by_id(fav_id)
    if fav and fav.user_id == current_user.id:
        del storage.favorites[fav_id]
        storage.save()
        flash('Удалено из избранного', 'success')
    return redirect(url_for('favorites'))


# ============================================================
# ОТЗЫВЫ
# ============================================================
@app.route('/reviews')
@login_required_for_page
def reviews():
    """Страница отзывов"""
    user_reviews = get_user_reviews(current_user.id)
    selected_movie = request.args.get('movie', '')
    return render_template('reviews.html', reviews=user_reviews, edit_mode=False, review=None, selected_movie=selected_movie)


@app.route('/reviews/add', methods=['POST'])
@login_required
def add_review():
    """Добавление отзыва"""
    movie = request.form.get('movie', '')
    text = request.form.get('text', '')
    pros = request.form.get('pros', '')
    cons = request.form.get('cons', '')
    rating_str = request.form.get('rating', '0')

    # Проверка на дубликат
    existing = get_user_reviews(current_user.id)
    for rev in existing:
        if rev.movie == movie:
            flash('Вы уже оставили отзыв на это произведение!', 'error')
            return redirect(url_for('reviews'))

    if not movie or not text or not pros or not cons or not rating_str:
        flash('Заполните все поля отзыва!', 'error')
        return redirect(url_for('reviews'))

    try:
        rating = float(rating_str)
    except ValueError:
        flash('Оценка должна быть числом!', 'error')
        return redirect(url_for('reviews'))

    rid = storage.next_rid
    review = Review(
        id=rid,
        user_id=current_user.id,
        user_name=current_user.login,
        movie=movie,
        text=text,
        pros=pros,
        cons=cons,
        rating=rating
    )
    storage.reviews[rid] = review.to_dict()
    storage.next_rid = rid + 1
    storage.save()
    flash('Отзыв добавлен!', 'success')
    return redirect(url_for('reviews'))


@app.route('/reviews/<int:review_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_review(review_id):
    """Редактирование отзыва"""
    review = get_review_by_id(review_id)
    if not review or review.user_id != current_user.id:
        flash('Отзыв не найден', 'error')
        return redirect(url_for('reviews'))

    if request.method == 'POST':
        movie = request.form.get('movie', review.movie)
        text = request.form.get('text', '')
        pros = request.form.get('pros', '')
        cons = request.form.get('cons', '')
        rating_str = request.form.get('rating', '0')

        if not text or not pros or not cons or not rating_str:
            flash('Заполните все поля отзыва!', 'error')
            return render_template('reviews.html', reviews=get_user_reviews(current_user.id), edit_mode=True, review=review)

        try:
            review.movie = movie
            review.text = text
            review.pros = pros
            review.cons = cons
            review.rating = float(rating_str)
            storage.reviews[review_id] = review.to_dict()
            storage.save()
            flash('Отзыв обновлён!', 'success')
            return redirect(url_for('reviews'))
        except ValueError:
            flash('Оценка должна быть числом!', 'error')
            return render_template('reviews.html', reviews=get_user_reviews(current_user.id), edit_mode=True, review=review)

    return render_template('reviews.html', reviews=get_user_reviews(current_user.id), edit_mode=True, review=review)


@app.route('/reviews/<int:review_id>/delete')
@login_required
def delete_review(review_id):
    """Удаление отзыва"""
    review = get_review_by_id(review_id)
    if review and review.user_id == current_user.id:
        del storage.reviews[review_id]
        storage.save()
        flash('Отзыв удалён', 'success')
    return redirect(url_for('reviews'))


# ============================================================
# УСТРОЙСТВА
# ============================================================
@app.route('/devices')
@login_required
def devices():
    """Мои устройства"""
    user_devices = get_user_devices(current_user.id)
    return render_template('devices.html', devices=user_devices, edit_mode=False)


@app.route('/devices/add', methods=['POST'])
@login_required
def add_device():
    """Добавление устройства"""
    device_type = request.form.get('device_type', '')
    ip = request.form.get('ip', '')

    if not device_type or not ip:
        flash('Заполните все поля!', 'error')
        return redirect(url_for('devices'))

    # Проверка IP
    parts = ip.split('.')
    if len(parts) != 4:
        flash('Неверный формат IP! Должен быть 255.255.255.255', 'error')
        return redirect(url_for('devices'))

    for part in parts:
        if not part.isdigit() or int(part) < 0 or int(part) > 255:
            flash('Каждое число в IP должно быть от 0 до 255!', 'error')
            return redirect(url_for('devices'))

    did = storage.next_did
    device = Device(
        id=did,
        user_id=current_user.id,
        name=device_type,
        ip=ip,
        is_current=False
    )
    storage.devices[did] = device.to_dict()
    storage.next_did = did + 1
    storage.save()
    flash('Устройство добавлено!', 'success')
    return redirect(url_for('devices'))


@app.route('/devices/<int:device_id>/delete')
@login_required
def delete_device(device_id):
    """Удаление устройства"""
    device = get_device_by_id(device_id)
    if device and device.user_id == current_user.id:
        del storage.devices[device_id]
        storage.save()
        flash('Устройство удалено', 'success')
    return redirect(url_for('devices'))


# ============================================================
# ФИЛЬМЫ И СЕРИАЛЫ
# ============================================================
@app.route('/movies')
@login_required_for_page
def movies():
    """Страница фильмов с сортировкой"""
    return render_template('movies.html')


@app.route('/series')
@login_required_for_page
def series():
    """Страница сериалов с сортировкой"""
    return render_template('series.html')


# ============================================================
# ПОИСК
# ============================================================
@app.route('/search')
@login_required_for_page
def search():
    """Поиск с выпадающими подсказками"""
    bg = request.args.get('bg', '10c7d1fcf281c78530237f233d0fb132ad739ff1.png')
    query = request.args.get('q', '')

    backgrounds = {
        '10c7d1fcf281c78530237f233d0fb132ad739ff1.png': {
            'logo': 'b115240f2fb0e6b58b5f946e4dd4a994f4de31b3.png',
            'rating1': '9.4', 'rating2': '9.5', 'rating3': '9.3',
            'desc': "18+ •Hell's Paradise •С 2023 •Аниме, Анимация"
        },
        '8c65eb3a0e2c30c053b1865c04d7c67778d7d75e.png': {
            'logo': '121469e694af8194ad1f9239ecb691c15e940a6d.png',
            'rating1': '9.8', 'rating2': '9.3', 'rating3': '9.0',
            'desc': '18+ •Oshi No Ko •С 2023 •Аниме, Анимация'
        },
        'ffabc34d7387f89a6698a476ea22cbb7a1436174.png': {
            'logo': 'e27fdd7f8560da5f1a752ddd2ef3adfb7e0979ed.png',
            'rating1': '9.1', 'rating2': '9.2', 'rating3': '9.5',
            'desc': '18+ Sentenced to Be a Hero •С 2023 •Аниме, Анимация'
        }
    }

    data = backgrounds.get(bg, backgrounds['10c7d1fcf281c78530237f233d0fb132ad739ff1.png'])
    return render_template('search.html', bg=bg, data=data, query=query)


# ============================================================
# СТРАНИЦЫ ПРОИЗВЕДЕНИЙ
# ============================================================
@app.route('/movie/<slug>')
@login_required_for_page
def movie_page(slug):
    """Страница отдельного фильма/сериала"""
    movies = {
        'токийский-гуль': {
            'title': 'Токийский гуль', 'year': '2014', 'genre': 'Аниме, Ужасы, Боевик',
            'rating': '8.9', 'poster': 'c2775018d784d10cb53a2bef266b8000e3e0b3ef.png',
            'desc': 'Кэн Канэки — обычный студент, который после роковой встречи становится полугулем.',
            'director': 'Сюхэй Морита', 'studio': 'Pierrot', 'episodes': '48 эпизодов'
        },
        'блич': {
            'title': 'Блич', 'year': '2004', 'genre': 'Аниме, Боевик, Фэнтези',
            'rating': '9.1', 'poster': '1d543e94f0880be19a483c8d47aee606922e0821.png',
            'desc': 'Итиго Куросаки получает силы синигами и защищает людей от злых духов.',
            'director': 'Нориюки Абэ', 'studio': 'Pierrot', 'episodes': '366 эпизодов'
        },
        'башня-бога': {
            'title': 'Башня бога', 'year': '2020', 'genre': 'Аниме, Фэнтези, Приключения',
            'rating': '9.0', 'poster': '8ba5c1b0d3f36c3d538c4c6b5fa39cee18721aad.png',
            'desc': 'Баам поднимается по загадочной Башне Бога, чтобы найти свою подругу Рахель.',
            'director': 'Такаси Сано', 'studio': 'Telecom Animation Film', 'episodes': '26 эпизодов'
        },
        'озорная-такаги': {
            'title': 'Озорная Такаги', 'year': '2018', 'genre': 'Аниме, Комедия, Романтика',
            'rating': '8.8', 'poster': '639e170644fccbc617d7d0284ac6cbb665f8acc0.png',
            'desc': 'Такаги-сан постоянно дразнит своего одноклассника Нисикату.',
            'director': 'Хироаки Акаги', 'studio': 'Shin-Ei Animation', 'episodes': '36 эпизодов'
        },
        'соседка': {
            'title': 'Соседка', 'year': '2022', 'genre': 'Драма, Мелодрама',
            'rating': '8.3', 'poster': 'bf30cc2f76623bef5d911c0d1327d60a1c6cfa54.png',
            'desc': 'История о неожиданной любви между соседями.',
            'director': 'Алексей Петров', 'studio': 'Film Studio', 'episodes': 'Фильм'
        },
        'байкеры': {
            'title': 'Байкеры', 'year': '2023', 'genre': 'Драма, Криминал',
            'rating': '8.6', 'poster': '88e435a7c847ed1dc11ab395d15651ade631b099.png',
            'desc': 'История мотоклуба, его участников и их борьбы за свободу.',
            'director': 'Джефф Николс', 'studio': '20th Century Studios', 'episodes': 'Фильм'
        },
        'эллен': {
            'title': 'Эллен', 'year': '2022', 'genre': 'Драма',
            'rating': '8.1', 'poster': 'da493e4893f7485057f91b19e8219ac6e8c9b92d.png',
            'desc': 'Драматическая история о девушке по имени Эллен.',
            'director': 'Мария Соколова', 'studio': 'Independent', 'episodes': 'Фильм'
        },
        'электра': {
            'title': 'Электра', 'year': '2021', 'genre': 'Боевик, Триллер',
            'rating': '8.4', 'poster': '300d3133b0b9db5648d174950a3138916bdfbd7c.png',
            'desc': 'Наёмная убийца Электра выполняет опасные задания по всему миру.',
            'director': 'Джеймс МакТиг', 'studio': 'Marvel Studios', 'episodes': 'Фильм'
        },
        'схватка': {
            'title': 'Схватка', 'year': '1995', 'genre': 'Боевик, Криминал, Триллер',
            'rating': '9.3', 'poster': '569f66e668bf42640a128b90b22a0eee07b742bb.png',
            'desc': 'Противостояние полицейского и профессионального преступника.',
            'director': 'Майкл Манн', 'studio': 'Warner Bros.', 'episodes': 'Фильм'
        },
        'однажды-в-америке': {
            'title': 'Однажды в Америке', 'year': '1984', 'genre': 'Драма, Криминал',
            'rating': '9.5', 'poster': '8bf5e1c85bf4fb56a9b0d3100625736557d9bec6.png',
            'desc': 'Эпическая история еврейских гангстеров в Нью-Йорке.',
            'director': 'Серджио Леоне', 'studio': 'Warner Bros.', 'episodes': 'Фильм'
        },
        'ничего-себе-поездочка': {
            'title': 'Ничего себе поездочка', 'year': '2023', 'genre': 'Комедия',
            'rating': '8.0', 'poster': 'b0a50baf971cd306ea2755fc86c9996f52aab07d.png',
            'desc': 'Весёлая комедия о неожиданном путешествии.',
            'director': 'Иван Иванов', 'studio': 'Comedy Studio', 'episodes': 'Фильм'
        },
        'семь-смертных-грехов': {
            'title': 'Семь смертных грехов', 'year': '2014', 'genre': 'Аниме, Фэнтези, Приключения',
            'rating': '9.2', 'poster': '070c24f39c69a473eea1c7694abad0b36c12cd8d.png',
            'desc': 'Группа рыцарей спасает королевство от тирании.',
            'director': 'Тэнсай Окамура', 'studio': 'A-1 Pictures', 'episodes': '100 эпизодов'
        },
        'нет-игры-нет-жизни': {
            'title': 'Нет игры — нет жизни', 'year': '2014', 'genre': 'Аниме, Фэнтези, Комедия',
            'rating': '9.1', 'poster': 'aa815c7789f8b1127b567dfcc4652d43789e51b8.png',
            'desc': 'Сора и Сиро попадают в мир, где всё решается через игры.',
            'director': 'Ацуко Исидзука', 'studio': 'Madhouse', 'episodes': '12 эпизодов'
        },
        'дандан': {
            'title': 'ДанДаДан', 'year': '2024', 'genre': 'Аниме, Комедия, Сверхъестественное',
            'rating': '8.9', 'poster': 'eb84fb68e51305efce074324fcc1aa828a066b22.png',
            'desc': 'Сверхъестественная комедия о призраках и инопланетянах.',
            'director': 'Фуга Ямасиро', 'studio': 'Science SARU', 'episodes': '12 эпизодов'
        },
        'клинок-рассекающий-демонов': {
            'title': 'Клинок, рассекающий демонов', 'year': '2019', 'genre': 'Аниме, Боевик, Драма',
            'rating': '9.6', 'poster': 'e2bd2ac5f375765a8b004e1c1331e1b9d7da788d.png',
            'desc': 'Тандзиро становится охотником на демонов, чтобы спасти свою сестру.',
            'director': 'Харуо Сотодзаки', 'studio': 'ufotable', 'episodes': '55 эпизодов'
        },
        'мастера-меча-онлайн': {
            'title': 'Мастера меча онлайн', 'year': '2012', 'genre': 'Аниме, Приключения, Фэнтези',
            'rating': '8.8', 'poster': '29c029d199300d08df699e57376d8af6db0e8167.png',
            'desc': 'Игроки застревают в виртуальной MMORPG.',
            'director': 'Томохико Ито', 'studio': 'A-1 Pictures', 'episodes': '96 эпизодов'
        }
    }

    movie = movies.get(slug)
    if not movie:
        flash('Произведение не найдено', 'error')
        return redirect(url_for('search'))

    return render_template('movie_page.html', movie=movie)


# ============================================================
# ЗАПУСК
# ============================================================
if __name__ == '__main__':
    app.run(debug=True)