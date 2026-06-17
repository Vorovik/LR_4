"""
2_LR.py (модифицированная версия для ЛР4)
Консольное приложение теперь работает через REST API сервера (ЛР3).
"""

import requests

API_BASE = "http://127.0.0.1:5000/api"


class ApiClient:
    def __init__(self, base_url: str):
        self.base = base_url.rstrip('/')
        self.token: str | None = None

    def _headers(self) -> dict:
        h = {"Content-Type": "application/json"}
        if self.token:
            h["X-Token"] = self.token
        return h

    def _req(self, method: str, path: str, data: dict = None):
        url = f"{self.base}{path}"
        try:
            resp = requests.request(method, url, headers=self._headers(), json=data, timeout=10)
            return resp.status_code, resp.json()
        except requests.exceptions.ConnectionError:
            print("\n[ОШИБКА] Не удалось подключиться к серверу.")
            return None, None
        except Exception as e:
            print(f"\n[ОШИБКА] {e}")
            return None, None

    def get(self, path): return self._req("GET", path)
    def post(self, path, data): return self._req("POST", path, data)
    def put(self, path, data): return self._req("PUT", path, data)
    def patch(self, path, data): return self._req("PATCH", path, data)
    def delete(self, path): return self._req("DELETE", path)


def inp(prompt: str) -> str:
    return input(f"{prompt}: ").strip()

def ok(msg: str):
    print(f"\n✓ {msg}")

def err(msg: str):
    print(f"\n✗ {msg}")

def sep():
    print("-" * 44)

def print_dict(d: dict, exclude=('password',)):
    for k, v in d.items():
        if k not in exclude:
            print(f"  {k:15}: {v}")

def handle(status, body):
    if status is None:
        return False
    if status < 300:
        msg = body.get("message", "OK")
        ok(msg)
        return True
    else:
        msg = body.get("error", str(body))
        err(msg)
        return False


client = ApiClient(API_BASE)
current_user: dict | None = None


# --- AUTH ---
def do_register():
    print("\n── РЕГИСТРАЦИЯ ──")
    email = inp("Email")
    password = inp("Пароль")
    status, body = client.post("/auth/register", {"email": email, "password": password})
    handle(status, body)

def do_login():
    global current_user
    print("\n── ВХОД ──")
    login = inp("Логин")
    password = inp("Пароль")
    status, body = client.post("/auth/login", {"login": login, "password": password})
    if status and status < 300:
        client.token = body["token"]
        current_user = body["user"]
        ok(f"Добро пожаловать, {current_user['login']}!")
    else:
        err(body.get("error", "Ошибка входа"))

def do_logout():
    global current_user
    client.post("/auth/logout", {})
    client.token = None
    current_user = None
    ok("Вы вышли")


# --- PROFILE ---
def do_me():
    print("\n── МОЙ ПРОФИЛЬ ──")
    status, body = client.get("/auth/me")
    if status and status < 300:
        print_dict(body)
    else:
        err(body.get("error", "Ошибка"))

def do_edit_profile():
    """PUT — полное обновление профиля (требует все поля)"""
    print("\n── РЕДАКТИРОВАТЬ ПРОФИЛЬ (PUT) ──")
    print("(Требуется заполнить все поля)")
    name = inp("Имя")
    email = inp("Email")
    gender = inp("Пол (male/female)")
    birth = inp("Дата рождения (ДД.ММ.ГГГГ)")
    status, body = client.put(f"/users/{current_user['id']}", {
        "name": name, "email": email, "gender": gender, "birth_date": birth
    })
    if handle(status, body):
        current_user.update({"name": name, "email": email})


# --- WALLET ---
def do_show_balance():
    print("\n── КОШЕЛЁК ──")
    status, body = client.get("/wallet")
    if status and status < 300:
        print(f"  Баланс: {body['balance']} руб.")
    else:
        err(body.get("error", "Ошибка"))

def do_add_balance():
    print("\n── ПОПОЛНЕНИЕ ──")
    try:
        amount = float(inp("Сумма (руб.)"))
    except ValueError:
        err("Введите число"); return
    status, body = client.post("/wallet/deposit", {"amount": amount})
    handle(status, body)


# --- SUBSCRIPTIONS ---
def do_show_subs():
    print("\n── МОИ ПОДПИСКИ ──")
    status, body = client.get("/subscriptions")
    if status and status < 300:
        if not body:
            print("  Подписок нет.")
        for s in body:
            sep(); print_dict(s)
        if body: sep()

def do_add_sub():
    print("\n── ОФОРМИТЬ ПОДПИСКУ ──")
    plan = inp("Тариф (basic/premium/family)")
    try:
        devices = int(inp("Кол-во устройств"))
        duration = int(inp("Длительность (месяцев)"))
    except ValueError:
        err("Введите целые числа"); return
    status, body = client.post("/subscriptions", {"plan": plan, "devices": devices, "duration": duration})
    handle(status, body)

def do_edit_sub():
    """PATCH — частичное обновление подписки"""
    print("\n── РЕДАКТИРОВАТЬ ПОДПИСКУ (PATCH) ──")
    do_show_subs()
    try:
        sid = int(inp("ID подписки"))
    except ValueError:
        err("Введите число"); return
    print("(Enter — оставить без изменений)")
    plan = inp("Тариф") or None
    devices_str = inp("Кол-во устройств")
    data = {}
    if plan: data["plan"] = plan
    if devices_str:
        try: data["devices"] = int(devices_str)
        except ValueError: err("Введите число"); return
    if not data:
        print("Ничего не изменено."); return
    status, body = client.patch(f"/subscriptions/{sid}", data)
    handle(status, body)

def do_del_sub():
    print("\n── ОТМЕНИТЬ ПОДПИСКУ ──")
    do_show_subs()
    try:
        sid = int(inp("ID подписки"))
    except ValueError:
        err("Введите число"); return
    status, body = client.delete(f"/subscriptions/{sid}")
    handle(status, body)


# --- REVIEWS ---
def do_show_reviews():
    print("\n── МОИ ОТЗЫВЫ ──")
    status, body = client.get("/reviews")
    if status and status < 300:
        if not body:
            print("  Отзывов нет.")
        for r in body:
            sep(); print_dict(r)
        if body: sep()

def do_add_review():
    print("\n── ДОБАВИТЬ ОТЗЫВ ──")
    movie = inp("Произведение")
    text = inp("Текст отзыва")
    pros = inp("Плюсы")
    cons = inp("Минусы")
    try:
        rating = float(inp("Оценка (0-10)"))
    except ValueError:
        err("Введите число"); return
    status, body = client.post("/reviews", {
        "movie": movie, "text": text, "pros": pros, "cons": cons, "rating": rating
    })
    handle(status, body)

def do_edit_review():
    """PUT — полное обновление отзыва (требует все поля)"""
    print("\n── РЕДАКТИРОВАТЬ ОТЗЫВ (PUT) ──")
    do_show_reviews()
    try:
        rid = int(inp("ID отзыва"))
    except ValueError:
        err("Введите число"); return
    print("(Требуется заполнить все поля)")
    movie = inp("Произведение")
    text = inp("Текст")
    pros = inp("Плюсы")
    cons = inp("Минусы")
    try:
        rating = float(inp("Оценка (0-10)"))
    except ValueError:
        err("Введите число"); return
    status, body = client.put(f"/reviews/{rid}", {
        "movie": movie, "text": text, "pros": pros, "cons": cons, "rating": rating
    })
    handle(status, body)

def do_del_review():
    print("\n── УДАЛИТЬ ОТЗЫВ ──")
    do_show_reviews()
    try:
        rid = int(inp("ID отзыва"))
    except ValueError:
        err("Введите число"); return
    status, body = client.delete(f"/reviews/{rid}")
    handle(status, body)


# --- FAVORITES ---
def do_show_favs():
    print("\n── МОЁ ИЗБРАННОЕ ──")
    status, body = client.get("/favorites")
    if status and status < 300:
        if not body:
            print("  Избранное пусто.")
        for f in body:
            sep(); print_dict(f)
        if body: sep()

def do_add_fav():
    print("\n── ДОБАВИТЬ В ИЗБРАННОЕ ──")
    movie = inp("Произведение")
    comment = inp("Комментарий (необязательно)")
    status, body = client.post("/favorites", {"movie": movie, "comment": comment})
    handle(status, body)

def do_edit_fav():
    """PUT — полное обновление избранного (требует все поля)"""
    print("\n── РЕДАКТИРОВАТЬ ИЗБРАННОЕ (PUT) ──")
    do_show_favs()
    try:
        fid = int(inp("ID записи"))
    except ValueError:
        err("Введите число"); return
    movie = inp("Произведение")
    comment = inp("Комментарий")
    status, body = client.put(f"/favorites/{fid}", {"movie": movie, "comment": comment})
    handle(status, body)

def do_del_fav():
    print("\n── УДАЛИТЬ ИЗ ИЗБРАННОГО ──")
    do_show_favs()
    try:
        fid = int(inp("ID записи"))
    except ValueError:
        err("Введите число"); return
    status, body = client.delete(f"/favorites/{fid}")
    handle(status, body)


# --- DEVICES ---
def do_show_devices():
    print("\n── МОИ УСТРОЙСТВА ──")
    status, body = client.get("/devices")
    if status and status < 300:
        if not body:
            print("  Устройств нет.")
        for d in body:
            sep(); print_dict(d)
        if body: sep()

def do_add_device():
    print("\n── ДОБАВИТЬ УСТРОЙСТВО ──")
    name = inp("Тип (Телевизор/Телефон/Планшет/ПК)")
    ip = inp("IP-адрес")
    status, body = client.post("/devices", {"name": name, "ip": ip})
    handle(status, body)

def do_edit_device():
    """PUT — полное обновление устройства (требует все поля)"""
    print("\n── РЕДАКТИРОВАТЬ УСТРОЙСТВО (PUT) ──")
    do_show_devices()
    try:
        did = int(inp("ID устройства"))
    except ValueError:
        err("Введите число"); return
    name = inp("Тип")
    ip = inp("IP-адрес")
    status, body = client.put(f"/devices/{did}", {"name": name, "ip": ip})
    handle(status, body)

def do_del_device():
    print("\n── УДАЛИТЬ УСТРОЙСТВО ──")
    do_show_devices()
    try:
        did = int(inp("ID устройства"))
    except ValueError:
        err("Введите число"); return
    status, body = client.delete(f"/devices/{did}")
    handle(status, body)


# ============================================================
# МЕНЮ
# ============================================================
def user_panel():
    while True:
        name = current_user['login'] if current_user else '?'
        print(f"\n{'=' * 44}\nПАНЕЛЬ: {name}\n{'=' * 44}")
        print("  1. Профиль\n  2. Кошелёк\n  3. Подписки\n  4. Отзывы\n  5. Избранное\n  6. Устройства\n  7. Выйти")
        try:
            c = int(input("\nВыбор: ").strip())
        except (ValueError, EOFError):
            print("Введите число"); continue

        if c == 1:
            menu("ПРОФИЛЬ", [
                ("Просмотр", do_me),
                ("Редактировать (PUT)", do_edit_profile),
            ])
        elif c == 2:
            menu("КОШЕЛЁК", [
                ("Баланс", do_show_balance),
                ("Пополнить", do_add_balance),
            ])
        elif c == 3:
            menu("ПОДПИСКИ", [
                ("Мои подписки", do_show_subs),
                ("Оформить", do_add_sub),
                ("Редактировать (PATCH)", do_edit_sub),
                ("Отменить", do_del_sub),
            ])
        elif c == 4:
            menu("ОТЗЫВЫ", [
                ("Мои отзывы", do_show_reviews),
                ("Добавить", do_add_review),
                ("Редактировать (PUT)", do_edit_review),
                ("Удалить", do_del_review),
            ])
        elif c == 5:
            menu("ИЗБРАННОЕ", [
                ("Моё избранное", do_show_favs),
                ("Добавить", do_add_fav),
                ("Редактировать (PUT)", do_edit_fav),
                ("Удалить", do_del_fav),
            ])
        elif c == 6:
            menu("УСТРОЙСТВА", [
                ("Мои устройства", do_show_devices),
                ("Добавить", do_add_device),
                ("Редактировать (PUT)", do_edit_device),
                ("Удалить", do_del_device),
            ])
        elif c == 7:
            do_logout()
            return


def menu(title: str, items: list):
    while True:
        print(f"\n{'=' * 44}\n{title}\n{'=' * 44}")
        numbered = [(i + 1, label, fn) for i, (label, fn) in enumerate(items)]
        for n, label, _ in numbered:
            print(f"  {n}. {label}")
        print("  0. Назад")
        try:
            choice = int(input("\nВыбор: ").strip())
        except (ValueError, EOFError):
            print("Введите число"); continue
        if choice == 0:
            return
        found = [fn for n, _, fn in numbered if n == choice]
        if found:
            found[0]()
            input("\n[Enter]")
        else:
            print("Неверный выбор")


def main():
    print("=" * 44)
    print("  Кино-сервис — консольный клиент (ЛР4)")
    print(f"  API: {API_BASE}")
    print("=" * 44)

    while True:
        if current_user:
            user_panel()
        else:
            print("\n── ГЛАВНОЕ МЕНЮ ──")
            print("  1. Войти\n  2. Зарегистрироваться\n  0. Выход")
            try:
                c = int(input("\nВыбор: ").strip())
            except (ValueError, EOFError):
                print("Введите число"); continue
            if c == 0:
                print("\nДо свидания!")
                break
            elif c == 1:
                do_login()
            elif c == 2:
                do_register()
            else:
                print("Неверный выбор")


if __name__ == "__main__":
    main()