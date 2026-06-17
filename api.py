"""
api.py — REST API для WSGI-приложения (ЛР3)
Подключается к app.py как Blueprint.

Все эндпоинты используют токен-аутентификацию:
  Header: X-Token: <token>
  Токен выдаётся при POST /api/auth/login

Swagger UI доступен по адресу /api/docs
"""

from flask import Blueprint, request, jsonify, current_app
from functools import wraps
from datetime import datetime, timedelta
import secrets

from models import (
    storage, User, Sub, Wallet, Review, Favorite, Device,
    get_user_by_id, get_user_by_login, get_wallet,
    get_user_subs, get_user_reviews, get_all_reviews,
    get_review_by_id, get_user_favorites, get_favorite_by_id,
    get_user_devices, get_device_by_id
)

api = Blueprint('api', __name__, url_prefix='/api')

# ============================================================
# ТОКЕНЫ СЕССИЙ (хранятся в памяти)
# ============================================================
_tokens: dict = {}   # token -> user_id


def _issue_token(user_id: int) -> str:
    token = secrets.token_hex(32)
    _tokens[token] = user_id
    return token


def _revoke_token(token: str):
    _tokens.pop(token, None)


def _user_from_token(token: str):
    uid = _tokens.get(token)
    if uid is None:
        return None
    return get_user_by_id(uid)


# ============================================================
# ДЕКОРАТОРЫ
# ============================================================
def token_required(f):
    """Требует X-Token в заголовке запроса."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = request.headers.get('X-Token', '')
        user = _user_from_token(token)
        if not user:
            return jsonify({'error': 'Unauthorized. Pass X-Token header.'}), 401
        return f(user, *args, **kwargs)
    return wrapper


def admin_required(f):
    """Требует токен пользователя с id=1 (условный администратор)."""
    @wraps(f)
    def wrapper(*args, **kwargs):
        token = request.headers.get('X-Token', '')
        user = _user_from_token(token)
        if not user:
            return jsonify({'error': 'Unauthorized'}), 401
        if user.id != 1:
            return jsonify({'error': 'Forbidden. Admin only.'}), 403
        return f(user, *args, **kwargs)
    return wrapper


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================
def _fmt_dt(dt):
    if isinstance(dt, datetime):
        return dt.strftime('%d.%m.%Y %H:%M')
    return str(dt) if dt else None


def _user_to_dict(u: User) -> dict:
    return {
        'id': u.id, 'login': u.login, 'email': u.email,
        'name': u.name, 'gender': u.gender,
        'birth_date': u.birth_date, 'created': _fmt_dt(u.created)
    }


def _sub_to_dict(s: Sub) -> dict:
    return {
        'id': s.id, 'user_id': s.user_id, 'plan': s.plan,
        'devices': s.devices, 'price': s.price, 'created': _fmt_dt(s.created)
    }


def _wallet_to_dict(w: Wallet) -> dict:
    return {'user_id': w.user_id, 'balance': w.balance, 'history': w.history}


def _review_to_dict(r: Review) -> dict:
    return {
        'id': r.id, 'user_id': r.user_id, 'user_name': r.user_name,
        'movie': r.movie, 'text': r.text, 'pros': r.pros,
        'cons': r.cons, 'rating': r.rating, 'created': _fmt_dt(r.created)
    }


def _fav_to_dict(f: Favorite) -> dict:
    return {
        'id': f.id, 'user_id': f.user_id,
        'movie': f.movie, 'comment': f.comment, 'created': _fmt_dt(f.created)
    }


def _device_to_dict(d: Device) -> dict:
    return {
        'id': d.id, 'user_id': d.user_id, 'name': d.name,
        'ip': d.ip, 'is_current': d.is_current, 'created': _fmt_dt(d.created)
    }


# ============================================================
# SWAGGER / OPENAPI SPEC
# ============================================================
OPENAPI_SPEC = {
    "openapi": "3.0.0",
    "info": {
        "title": "Cinema API (ЛР3)",
        "version": "1.0.0",
        "description": (
            "REST API для кино-сервиса. "
            "Используйте POST /api/auth/login для получения токена, "
            "затем передавайте его в заголовке **X-Token**."
        )
    },
    "servers": [{"url": "/"}],
    "components": {
        "securitySchemes": {
            "TokenAuth": {
                "type": "apiKey",
                "in": "header",
                "name": "X-Token"
            }
        }
    },
    "security": [{"TokenAuth": []}],
    "paths": {
        # --- AUTH ---
        "/api/auth/register": {
            "post": {
                "tags": ["Auth"],
                "summary": "Регистрация пользователя",
                "security": [],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["email", "password"],
                        "properties": {
                            "email":    {"type": "string", "example": "user@example.com"},
                            "password": {"type": "string", "example": "secret123"}
                        }
                    }}}
                },
                "responses": {
                    "201": {"description": "Пользователь создан"},
                    "400": {"description": "Ошибка валидации"}
                }
            }
        },
        "/api/auth/login": {
            "post": {
                "tags": ["Auth"],
                "summary": "Вход и получение токена",
                "security": [],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["login", "password"],
                        "properties": {
                            "login":    {"type": "string", "example": "user"},
                            "password": {"type": "string", "example": "secret123"}
                        }
                    }}}
                },
                "responses": {
                    "200": {"description": "Возвращает токен и данные пользователя"},
                    "401": {"description": "Неверные данные"}
                }
            }
        },
        "/api/auth/logout": {
            "post": {
                "tags": ["Auth"],
                "summary": "Выход (отзыв токена)",
                "responses": {
                    "200": {"description": "Токен отозван"},
                    "401": {"description": "Не авторизован"}
                }
            }
        },
        "/api/auth/me": {
            "get": {
                "tags": ["Auth"],
                "summary": "Данные текущего пользователя",
                "responses": {
                    "200": {"description": "Профиль"},
                    "401": {"description": "Не авторизован"}
                }
            }
        },
        # --- USERS (admin) ---
        "/api/users": {
            "get": {
                "tags": ["Users (admin)"],
                "summary": "Список всех пользователей",
                "responses": {"200": {"description": "Массив пользователей"}}
            },
            "post": {
                "tags": ["Users (admin)"],
                "summary": "Создать пользователя",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["email", "password"],
                        "properties": {
                            "email": {"type": "string"},
                            "password": {"type": "string"},
                            "name": {"type": "string"},
                            "gender": {"type": "string"},
                            "birth_date": {"type": "string", "example": "01.01.1990"}
                        }
                    }}}
                },
                "responses": {"201": {"description": "Пользователь создан"}}
            }
        },
        "/api/users/{user_id}": {
            "get": {
                "tags": ["Users (admin)"],
                "summary": "Получить пользователя по ID",
                "parameters": [{"name": "user_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Пользователь"}, "404": {"description": "Не найден"}}
            },
            "put": {
                "tags": ["Users (admin)"],
                "summary": "Полное обновление пользователя",
                "parameters": [{"name": "user_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {
                            "login": {"type": "string"}, "email": {"type": "string"},
                            "password": {"type": "string"}, "name": {"type": "string"},
                            "gender": {"type": "string"}, "birth_date": {"type": "string"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлён"}}
            },
            "patch": {
                "tags": ["Users (admin)"],
                "summary": "Частичное обновление пользователя",
                "parameters": [{"name": "user_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {
                            "login": {"type": "string"}, "email": {"type": "string"},
                            "password": {"type": "string"}, "name": {"type": "string"},
                            "gender": {"type": "string"}, "birth_date": {"type": "string"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлён"}}
            },
            "delete": {
                "tags": ["Users (admin)"],
                "summary": "Удалить пользователя",
                "parameters": [{"name": "user_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Удалён"}, "404": {"description": "Не найден"}}
            }
        },
        # --- WALLET ---
        "/api/wallet": {
            "get": {
                "tags": ["Wallet"],
                "summary": "Баланс и история",
                "responses": {"200": {"description": "Кошелёк"}}
            }
        },
        "/api/wallet/deposit": {
            "post": {
                "tags": ["Wallet"],
                "summary": "Пополнить баланс",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["amount"],
                        "properties": {"amount": {"type": "number", "example": 500}}
                    }}}
                },
                "responses": {"200": {"description": "Баланс пополнен"}}
            }
        },
        # --- SUBSCRIPTIONS ---
        "/api/subscriptions": {
            "get": {
                "tags": ["Subscriptions"],
                "summary": "Мои подписки",
                "responses": {"200": {"description": "Список подписок"}}
            },
            "post": {
                "tags": ["Subscriptions"],
                "summary": "Оформить подписку",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["plan", "devices"],
                        "properties": {
                            "plan":    {"type": "string", "enum": ["basic", "premium", "family"]},
                            "devices": {"type": "integer", "example": 2},
                            "duration": {"type": "integer", "example": 1}
                        }
                    }}}
                },
                "responses": {
                    "201": {"description": "Подписка оформлена"},
                    "402": {"description": "Недостаточно средств"}
                }
            }
        },
        "/api/subscriptions/{sub_id}": {
            "get": {
                "tags": ["Subscriptions"],
                "summary": "Получить подписку по ID",
                "parameters": [{"name": "sub_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Подписка"}}
            },
            "put": {
                "tags": ["Subscriptions"],
                "summary": "Полное обновление подписки",
                "parameters": [{"name": "sub_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["plan", "devices"],
                        "properties": {
                            "plan": {"type": "string"}, "devices": {"type": "integer"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлена"}}
            },
            "patch": {
                "tags": ["Subscriptions"],
                "summary": "Частичное обновление подписки",
                "parameters": [{"name": "sub_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {
                            "plan": {"type": "string"}, "devices": {"type": "integer"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлена"}}
            },
            "delete": {
                "tags": ["Subscriptions"],
                "summary": "Отменить подписку (возврат средств)",
                "parameters": [{"name": "sub_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Отменена"}}
            }
        },
        # --- REVIEWS ---
        "/api/reviews": {
            "get": {
                "tags": ["Reviews"],
                "summary": "Мои отзывы",
                "responses": {"200": {"description": "Список отзывов"}}
            },
            "post": {
                "tags": ["Reviews"],
                "summary": "Добавить отзыв",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["movie", "text", "pros", "cons", "rating"],
                        "properties": {
                            "movie":  {"type": "string"},
                            "text":   {"type": "string"},
                            "pros":   {"type": "string"},
                            "cons":   {"type": "string"},
                            "rating": {"type": "number", "minimum": 0, "maximum": 10}
                        }
                    }}}
                },
                "responses": {"201": {"description": "Отзыв добавлен"}}
            }
        },
        "/api/reviews/{review_id}": {
            "get": {
                "tags": ["Reviews"],
                "summary": "Получить отзыв по ID",
                "parameters": [{"name": "review_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Отзыв"}}
            },
            "put": {
                "tags": ["Reviews"],
                "summary": "Полное обновление отзыва",
                "parameters": [{"name": "review_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["movie", "text", "pros", "cons", "rating"],
                        "properties": {
                            "movie": {"type": "string"}, "text": {"type": "string"},
                            "pros": {"type": "string"}, "cons": {"type": "string"},
                            "rating": {"type": "number"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлён"}}
            },
            "patch": {
                "tags": ["Reviews"],
                "summary": "Частичное обновление отзыва",
                "parameters": [{"name": "review_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {
                            "movie": {"type": "string"}, "text": {"type": "string"},
                            "pros": {"type": "string"}, "cons": {"type": "string"},
                            "rating": {"type": "number"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлён"}}
            },
            "delete": {
                "tags": ["Reviews"],
                "summary": "Удалить отзыв",
                "parameters": [{"name": "review_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Удалён"}}
            }
        },
        # --- FAVORITES ---
        "/api/favorites": {
            "get": {
                "tags": ["Favorites"],
                "summary": "Моё избранное",
                "responses": {"200": {"description": "Список"}}
            },
            "post": {
                "tags": ["Favorites"],
                "summary": "Добавить в избранное",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["movie"],
                        "properties": {
                            "movie":   {"type": "string"},
                            "comment": {"type": "string"}
                        }
                    }}}
                },
                "responses": {"201": {"description": "Добавлено"}}
            }
        },
        "/api/favorites/{fav_id}": {
            "get": {
                "tags": ["Favorites"],
                "summary": "Получить запись избранного",
                "parameters": [{"name": "fav_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Запись"}}
            },
            "patch": {
                "tags": ["Favorites"],
                "summary": "Обновить комментарий",
                "parameters": [{"name": "fav_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {"comment": {"type": "string"}}
                    }}}
                },
                "responses": {"200": {"description": "Обновлено"}}
            },
            "put": {
                "tags": ["Favorites"],
                "summary": "Полное обновление записи избранного",
                "parameters": [{"name": "fav_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["movie", "comment"],
                        "properties": {
                            "movie": {"type": "string"}, "comment": {"type": "string"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлено"}}
            },
            "delete": {
                "tags": ["Favorites"],
                "summary": "Удалить из избранного",
                "parameters": [{"name": "fav_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Удалено"}}
            }
        },
        # --- DEVICES ---
        "/api/devices": {
            "get": {
                "tags": ["Devices"],
                "summary": "Мои устройства",
                "responses": {"200": {"description": "Список"}}
            },
            "post": {
                "tags": ["Devices"],
                "summary": "Добавить устройство",
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["name", "ip"],
                        "properties": {
                            "name": {"type": "string", "example": "Телевизор"},
                            "ip":   {"type": "string", "example": "192.168.1.10"}
                        }
                    }}}
                },
                "responses": {"201": {"description": "Добавлено"}}
            }
        },
        "/api/devices/{device_id}": {
            "get": {
                "tags": ["Devices"],
                "summary": "Получить устройство по ID",
                "parameters": [{"name": "device_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Устройство"}}
            },
            "put": {
                "tags": ["Devices"],
                "summary": "Полное обновление устройства",
                "parameters": [{"name": "device_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["name", "ip"],
                        "properties": {
                            "name": {"type": "string"}, "ip": {"type": "string"},
                            "is_current": {"type": "boolean"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлено"}}
            },
            "patch": {
                "tags": ["Devices"],
                "summary": "Частичное обновление устройства",
                "parameters": [{"name": "device_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "requestBody": {
                    "required": True,
                    "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"}, "ip": {"type": "string"},
                            "is_current": {"type": "boolean"}
                        }
                    }}}
                },
                "responses": {"200": {"description": "Обновлено"}}
            },
            "delete": {
                "tags": ["Devices"],
                "summary": "Удалить устройство",
                "parameters": [{"name": "device_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                "responses": {"200": {"description": "Удалено"}}
            }
        }
    }
}


# ============================================================
# SWAGGER UI
# ============================================================
SWAGGER_HTML = """<!DOCTYPE html>
<html>
<head>
  <title>Cinema API Docs</title>
  <meta charset="utf-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css">
</head>
<body>
<div id="swagger-ui"></div>
<script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
<script>
  SwaggerUIBundle({
    url: "/api/openapi.json",
    dom_id: '#swagger-ui',
    presets: [SwaggerUIBundle.presets.apis, SwaggerUIBundle.SwaggerUIStandalonePreset],
    layout: "BaseLayout",
    persistAuthorization: true
  })
</script>
</body>
</html>"""


@api.route('/docs')
def swagger_ui():
    return SWAGGER_HTML, 200, {'Content-Type': 'text/html'}


@api.route('/openapi.json')
def openapi_spec():
    return jsonify(OPENAPI_SPEC)


# ============================================================
# AUTH
# ============================================================
@api.route('/auth/register', methods=['POST'])
def auth_register():
    """Регистрация нового пользователя."""
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()

    if not email or '@' not in email:
        return jsonify({'error': 'Некорректный email'}), 400
    if not password or len(password) < 6:
        return jsonify({'error': 'Пароль должен быть минимум 6 символов'}), 400

    login = email.split('@')[0]
    if get_user_by_login(login):
        return jsonify({'error': 'Логин уже занят'}), 400

    uid = storage.next_uid
    user = User(id=uid, login=login, password=password, email=email)
    wallet = Wallet(user_id=uid)
    storage.users[uid] = user.to_dict()
    storage.wallets[uid] = wallet.to_dict()
    storage.next_uid = uid + 1
    storage.save()
    return jsonify({'message': 'Регистрация успешна', 'user': _user_to_dict(user)}), 201


@api.route('/auth/login', methods=['POST'])
def auth_login():
    """Вход и выдача токена."""
    data = request.get_json(silent=True) or {}
    login = data.get('login', '').strip()
    password = data.get('password', '').strip()

    user = get_user_by_login(login)
    if not user or user.password != password:
        return jsonify({'error': 'Неверный логин или пароль'}), 401

    token = _issue_token(user.id)
    return jsonify({'token': token, 'user': _user_to_dict(user)})


@api.route('/auth/logout', methods=['POST'])
@token_required
def auth_logout(current_user):
    """Выход — отзыв токена."""
    token = request.headers.get('X-Token', '')
    _revoke_token(token)
    return jsonify({'message': 'Вы вышли'})


@api.route('/auth/me', methods=['GET'])
@token_required
def auth_me(current_user):
    """Данные текущего пользователя."""
    return jsonify(_user_to_dict(current_user))


# ============================================================
# USERS (admin-only: user_id=1)
# ============================================================
@api.route('/users', methods=['GET'])
@admin_required
def users_list(current_user):
    """GET /api/users — список всех пользователей."""
    result = [_user_to_dict(User.from_dict(u)) for u in storage.users.values()]
    return jsonify(result)


@api.route('/users', methods=['POST'])
@admin_required
def users_create(current_user):
    """POST /api/users — создать пользователя."""
    data = request.get_json(silent=True) or {}
    email = data.get('email', '').strip()
    password = data.get('password', '').strip()
    if not email or '@' not in email:
        return jsonify({'error': 'Некорректный email'}), 400
    if not password or len(password) < 6:
        return jsonify({'error': 'Пароль слишком короткий'}), 400
    login = email.split('@')[0]
    if get_user_by_login(login):
        return jsonify({'error': 'Логин занят'}), 400

    uid = storage.next_uid
    user = User(
        id=uid, login=login, password=password, email=email,
        name=data.get('name', ''), gender=data.get('gender', ''),
        birth_date=data.get('birth_date', '')
    )
    storage.users[uid] = user.to_dict()
    storage.wallets[uid] = Wallet(user_id=uid).to_dict()
    storage.next_uid = uid + 1
    storage.save()
    return jsonify(_user_to_dict(user)), 201


@api.route('/users/<int:user_id>', methods=['GET'])
@admin_required
def users_get(current_user, user_id):
    """GET /api/users/<id>"""
    u = get_user_by_id(user_id)
    if not u:
        return jsonify({'error': 'Пользователь не найден'}), 404
    return jsonify(_user_to_dict(u))


@api.route('/users/<int:user_id>', methods=['PUT'])
@admin_required
def users_put(current_user, user_id):
    """PUT /api/users/<id> — полное обновление."""
    u = get_user_by_id(user_id)
    if not u:
        return jsonify({'error': 'Не найден'}), 404
    data = request.get_json(silent=True) or {}
    u.login = data.get('login', u.login)
    u.email = data.get('email', u.email)
    u.name = data.get('name', '')
    u.gender = data.get('gender', '')
    u.birth_date = data.get('birth_date', '')
    if data.get('password'):
        u.password = data['password']
    storage.users[user_id] = u.to_dict()
    storage.save()
    return jsonify(_user_to_dict(u))


@api.route('/users/<int:user_id>', methods=['PATCH'])
@admin_required
def users_patch(current_user, user_id):
    """PATCH /api/users/<id> — частичное обновление."""
    u = get_user_by_id(user_id)
    if not u:
        return jsonify({'error': 'Не найден'}), 404
    data = request.get_json(silent=True) or {}
    if 'login' in data: u.login = data['login']
    if 'email' in data: u.email = data['email']
    if 'name' in data: u.name = data['name']
    if 'gender' in data: u.gender = data['gender']
    if 'birth_date' in data: u.birth_date = data['birth_date']
    if 'password' in data: u.password = data['password']
    storage.users[user_id] = u.to_dict()
    storage.save()
    return jsonify(_user_to_dict(u))


@api.route('/users/<int:user_id>', methods=['DELETE'])
@admin_required
def users_delete(current_user, user_id):
    """DELETE /api/users/<id>"""
    if user_id not in storage.users:
        return jsonify({'error': 'Не найден'}), 404
    del storage.users[user_id]
    for sid in [k for k, s in storage.subs.items() if s['user_id'] == user_id]:
        del storage.subs[sid]
    storage.wallets.pop(user_id, None)
    storage.save()
    return jsonify({'message': f'Пользователь {user_id} удалён'})


# ============================================================
# WALLET
# ============================================================
@api.route('/wallet', methods=['GET'])
@token_required
def wallet_get(current_user):
    """GET /api/wallet"""
    w = get_wallet(current_user.id)
    return jsonify(_wallet_to_dict(w))


@api.route('/wallet/deposit', methods=['POST'])
@token_required
def wallet_deposit(current_user):
    """POST /api/wallet/deposit"""
    data = request.get_json(silent=True) or {}
    try:
        amount = float(data.get('amount', 0))
    except (TypeError, ValueError):
        return jsonify({'error': 'Некорректная сумма'}), 400
    w = get_wallet(current_user.id)
    if not w.add(amount):
        return jsonify({'error': 'Минимальная сумма — 1 рубль'}), 400
    storage.wallets[current_user.id] = w.to_dict()
    storage.save()
    return jsonify({'message': f'Пополнено на {amount} руб.', 'balance': w.balance})


# ============================================================
# SUBSCRIPTIONS
# ============================================================
@api.route('/subscriptions', methods=['GET'])
@token_required
def subs_list(current_user):
    """GET /api/subscriptions"""
    return jsonify([_sub_to_dict(s) for s in get_user_subs(current_user.id)])


@api.route('/subscriptions', methods=['POST'])
@token_required
def subs_create(current_user):
    """POST /api/subscriptions"""
    data = request.get_json(silent=True) or {}
    plan = data.get('plan', 'basic')
    if plan not in Sub.PRICES:
        return jsonify({'error': f'Неверный тариф. Доступны: {list(Sub.PRICES.keys())}'}), 400
    try:
        devices = int(data.get('devices', 1))
        duration = int(data.get('duration', 1))
    except (TypeError, ValueError):
        return jsonify({'error': 'devices и duration должны быть целыми числами'}), 400
    if devices < 1: return jsonify({'error': 'devices >= 1'}), 400
    if duration < 1: return jsonify({'error': 'duration >= 1'}), 400

    sid = storage.next_sid
    sub = Sub(id=sid, user_id=current_user.id, plan=plan, devices=devices, duration=duration)
    total = sub.price * duration

    w = get_wallet(current_user.id)
    if not w.pay(total):
        return jsonify({'error': f'Недостаточно средств. Нужно {total}, баланс {w.balance}'}), 402
    sub.price = total
    storage.subs[sid] = sub.to_dict()
    storage.wallets[current_user.id] = w.to_dict()
    storage.next_sid = sid + 1
    storage.save()
    return jsonify({'message': f'Подписка оформлена. Списано {total} руб.', 'sub': _sub_to_dict(sub)}), 201


@api.route('/subscriptions/<int:sub_id>', methods=['GET'])
@token_required
def subs_get(current_user, sub_id):
    """GET /api/subscriptions/<id>"""
    data = storage.subs.get(sub_id)
    if not data or data['user_id'] != current_user.id:
        return jsonify({'error': 'Не найдена'}), 404
    return jsonify(_sub_to_dict(Sub.from_dict(data)))


@api.route('/subscriptions/<int:sub_id>', methods=['PUT'])
@token_required
def subs_put(current_user, sub_id):
    """PUT /api/subscriptions/<id> — полное обновление (перерасчёт цены)."""
    data_store = storage.subs.get(sub_id)
    if not data_store or data_store['user_id'] != current_user.id:
        return jsonify({'error': 'Не найдена'}), 404
    body = request.get_json(silent=True) or {}
    plan = body.get('plan', data_store['plan'])
    if plan not in Sub.PRICES:
        return jsonify({'error': 'Неверный тариф'}), 400
    try:
        devices = int(body.get('devices', data_store['devices']))
    except (TypeError, ValueError):
        return jsonify({'error': 'devices должен быть числом'}), 400
    sub = Sub.from_dict(data_store)
    old_price = sub.price
    sub.update(plan, devices)
    w = get_wallet(current_user.id)
    if sub.price > old_price:
        if not w.pay(sub.price - old_price):
            return jsonify({'error': 'Недостаточно средств для доплаты'}), 402
    elif sub.price < old_price:
        w.add(old_price - sub.price)
    storage.subs[sub_id] = sub.to_dict()
    storage.wallets[current_user.id] = w.to_dict()
    storage.save()
    return jsonify({'message': 'Подписка обновлена', 'sub': _sub_to_dict(sub)})


@api.route('/subscriptions/<int:sub_id>', methods=['PATCH'])
@token_required
def subs_patch(current_user, sub_id):
    """PATCH /api/subscriptions/<id> — частичное обновление."""
    data_store = storage.subs.get(sub_id)
    if not data_store or data_store['user_id'] != current_user.id:
        return jsonify({'error': 'Не найдена'}), 404
    body = request.get_json(silent=True) or {}
    sub = Sub.from_dict(data_store)
    old_price = sub.price
    plan = body.get('plan', sub.plan)
    devices = int(body.get('devices', sub.devices))
    if plan not in Sub.PRICES:
        return jsonify({'error': 'Неверный тариф'}), 400
    sub.update(plan, devices)
    w = get_wallet(current_user.id)
    if sub.price > old_price:
        if not w.pay(sub.price - old_price):
            return jsonify({'error': 'Недостаточно средств'}), 402
    elif sub.price < old_price:
        w.add(old_price - sub.price)
    storage.subs[sub_id] = sub.to_dict()
    storage.wallets[current_user.id] = w.to_dict()
    storage.save()
    return jsonify({'message': 'Подписка обновлена', 'sub': _sub_to_dict(sub)})


@api.route('/subscriptions/<int:sub_id>', methods=['DELETE'])
@token_required
def subs_delete(current_user, sub_id):
    """DELETE /api/subscriptions/<id> — отмена с возвратом."""
    data_store = storage.subs.get(sub_id)
    if not data_store or data_store['user_id'] != current_user.id:
        return jsonify({'error': 'Не найдена'}), 404
    sub = Sub.from_dict(data_store)
    w = get_wallet(current_user.id)
    w.add(sub.price)
    del storage.subs[sub_id]
    storage.wallets[current_user.id] = w.to_dict()
    storage.save()
    return jsonify({'message': f'Подписка отменена. Возвращено {sub.price} руб.'})


# ============================================================
# REVIEWS
# ============================================================
@api.route('/reviews', methods=['GET'])
@token_required
def reviews_list(current_user):
    return jsonify([_review_to_dict(r) for r in get_user_reviews(current_user.id)])


@api.route('/reviews', methods=['POST'])
@token_required
def reviews_create(current_user):
    data = request.get_json(silent=True) or {}
    movie = data.get('movie', '').strip()
    text = data.get('text', '').strip()
    pros = data.get('pros', '').strip()
    cons = data.get('cons', '').strip()
    try:
        rating = float(data.get('rating', 0))
    except (TypeError, ValueError):
        return jsonify({'error': 'rating должен быть числом'}), 400

    if not all([movie, text, pros, cons]):
        return jsonify({'error': 'Заполните все поля: movie, text, pros, cons, rating'}), 400

    for r in get_user_reviews(current_user.id):
        if r.movie == movie:
            return jsonify({'error': 'Вы уже оставили отзыв на это произведение'}), 400

    rid = storage.next_rid
    review = Review(
        id=rid, user_id=current_user.id, user_name=current_user.login,
        movie=movie, text=text, pros=pros, cons=cons, rating=rating
    )
    storage.reviews[rid] = review.to_dict()
    storage.next_rid = rid + 1
    storage.save()
    return jsonify({'message': 'Отзыв добавлен', 'review': _review_to_dict(review)}), 201


@api.route('/reviews/<int:review_id>', methods=['GET'])
@token_required
def reviews_get(current_user, review_id):
    r = get_review_by_id(review_id)
    if not r or r.user_id != current_user.id:
        return jsonify({'error': 'Не найден'}), 404
    return jsonify(_review_to_dict(r))


@api.route('/reviews/<int:review_id>', methods=['PUT'])
@token_required
def reviews_put(current_user, review_id):
    r = get_review_by_id(review_id)
    if not r or r.user_id != current_user.id:
        return jsonify({'error': 'Не найден'}), 404
    data = request.get_json(silent=True) or {}
    r.movie = data.get('movie', r.movie)
    r.text = data.get('text', '')
    r.pros = data.get('pros', '')
    r.cons = data.get('cons', '')
    try:
        r.rating = float(data.get('rating', r.rating))
    except (TypeError, ValueError):
        return jsonify({'error': 'Некорректный rating'}), 400
    storage.reviews[review_id] = r.to_dict()
    storage.save()
    return jsonify({'message': 'Обновлён', 'review': _review_to_dict(r)})


@api.route('/reviews/<int:review_id>', methods=['PATCH'])
@token_required
def reviews_patch(current_user, review_id):
    r = get_review_by_id(review_id)
    if not r or r.user_id != current_user.id:
        return jsonify({'error': 'Не найден'}), 404
    data = request.get_json(silent=True) or {}
    if 'movie' in data: r.movie = data['movie']
    if 'text' in data: r.text = data['text']
    if 'pros' in data: r.pros = data['pros']
    if 'cons' in data: r.cons = data['cons']
    if 'rating' in data:
        try: r.rating = float(data['rating'])
        except (TypeError, ValueError): return jsonify({'error': 'Некорректный rating'}), 400
    storage.reviews[review_id] = r.to_dict()
    storage.save()
    return jsonify({'message': 'Обновлён', 'review': _review_to_dict(r)})


@api.route('/reviews/<int:review_id>', methods=['DELETE'])
@token_required
def reviews_delete(current_user, review_id):
    r = get_review_by_id(review_id)
    if not r or r.user_id != current_user.id:
        return jsonify({'error': 'Не найден'}), 404
    del storage.reviews[review_id]
    storage.save()
    return jsonify({'message': 'Отзыв удалён'})


# ============================================================
# FAVORITES
# ============================================================
@api.route('/favorites', methods=['GET'])
@token_required
def favs_list(current_user):
    return jsonify([_fav_to_dict(f) for f in get_user_favorites(current_user.id)])


@api.route('/favorites', methods=['POST'])
@token_required
def favs_create(current_user):
    data = request.get_json(silent=True) or {}
    movie = data.get('movie', '').strip()
    if not movie:
        return jsonify({'error': 'Укажите movie'}), 400
    for f in get_user_favorites(current_user.id):
        if f.movie == movie:
            return jsonify({'error': 'Уже в избранном'}), 400
    fid = storage.next_fid
    fav = Favorite(id=fid, user_id=current_user.id,
                   movie=movie, comment=data.get('comment', ''))
    storage.favorites[fid] = fav.to_dict()
    storage.next_fid = fid + 1
    storage.save()
    return jsonify({'message': 'Добавлено', 'favorite': _fav_to_dict(fav)}), 201


@api.route('/favorites/<int:fav_id>', methods=['GET'])
@token_required
def favs_get(current_user, fav_id):
    f = get_favorite_by_id(fav_id)
    if not f or f.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    return jsonify(_fav_to_dict(f))


@api.route('/favorites/<int:fav_id>', methods=['PUT'])
@token_required
def favs_put(current_user, fav_id):
    f = get_favorite_by_id(fav_id)
    if not f or f.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    data = request.get_json(silent=True) or {}
    f.movie = data.get('movie', f.movie)
    f.comment = data.get('comment', '')
    storage.favorites[fav_id] = f.to_dict()
    storage.save()
    return jsonify({'message': 'Обновлено', 'favorite': _fav_to_dict(f)})


@api.route('/favorites/<int:fav_id>', methods=['PATCH'])
@token_required
def favs_patch(current_user, fav_id):
    f = get_favorite_by_id(fav_id)
    if not f or f.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    data = request.get_json(silent=True) or {}
    if 'movie' in data: f.movie = data['movie']
    if 'comment' in data: f.comment = data['comment']
    storage.favorites[fav_id] = f.to_dict()
    storage.save()
    return jsonify({'message': 'Обновлено', 'favorite': _fav_to_dict(f)})


@api.route('/favorites/<int:fav_id>', methods=['DELETE'])
@token_required
def favs_delete(current_user, fav_id):
    f = get_favorite_by_id(fav_id)
    if not f or f.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    del storage.favorites[fav_id]
    storage.save()
    return jsonify({'message': 'Удалено из избранного'})


# ============================================================
# DEVICES
# ============================================================
@api.route('/devices', methods=['GET'])
@token_required
def devices_list(current_user):
    return jsonify([_device_to_dict(d) for d in get_user_devices(current_user.id)])


@api.route('/devices', methods=['POST'])
@token_required
def devices_create(current_user):
    data = request.get_json(silent=True) or {}
    name = data.get('name', '').strip()
    ip = data.get('ip', '').strip()
    if not name or not ip:
        return jsonify({'error': 'Укажите name и ip'}), 400
    parts = ip.split('.')
    if len(parts) != 4 or not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return jsonify({'error': 'Неверный формат IP'}), 400
    did = storage.next_did
    device = Device(id=did, user_id=current_user.id, name=name, ip=ip)
    storage.devices[did] = device.to_dict()
    storage.next_did = did + 1
    storage.save()
    return jsonify({'message': 'Устройство добавлено', 'device': _device_to_dict(device)}), 201


@api.route('/devices/<int:device_id>', methods=['GET'])
@token_required
def devices_get(current_user, device_id):
    d = get_device_by_id(device_id)
    if not d or d.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    return jsonify(_device_to_dict(d))


@api.route('/devices/<int:device_id>', methods=['PUT'])
@token_required
def devices_put(current_user, device_id):
    d = get_device_by_id(device_id)
    if not d or d.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    data = request.get_json(silent=True) or {}
    d.name = data.get('name', d.name)
    ip = data.get('ip', d.ip)
    parts = ip.split('.')
    if len(parts) != 4 or not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
        return jsonify({'error': 'Неверный формат IP'}), 400
    d.ip = ip
    d.is_current = bool(data.get('is_current', d.is_current))
    storage.devices[device_id] = d.to_dict()
    storage.save()
    return jsonify({'message': 'Обновлено', 'device': _device_to_dict(d)})


@api.route('/devices/<int:device_id>', methods=['PATCH'])
@token_required
def devices_patch(current_user, device_id):
    d = get_device_by_id(device_id)
    if not d or d.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    data = request.get_json(silent=True) or {}
    if 'name' in data: d.name = data['name']
    if 'ip' in data:
        ip = data['ip']
        parts = ip.split('.')
        if len(parts) != 4 or not all(p.isdigit() and 0 <= int(p) <= 255 for p in parts):
            return jsonify({'error': 'Неверный формат IP'}), 400
        d.ip = ip
    if 'is_current' in data: d.is_current = bool(data['is_current'])
    storage.devices[device_id] = d.to_dict()
    storage.save()
    return jsonify({'message': 'Обновлено', 'device': _device_to_dict(d)})


@api.route('/devices/<int:device_id>', methods=['DELETE'])
@token_required
def devices_delete(current_user, device_id):
    d = get_device_by_id(device_id)
    if not d or d.user_id != current_user.id:
        return jsonify({'error': 'Не найдено'}), 404
    del storage.devices[device_id]
    storage.save()
    return jsonify({'message': 'Устройство удалено'})
