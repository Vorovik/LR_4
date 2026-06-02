from dataclasses import dataclass
from datetime import datetime
import pickle
from typing import Dict, Optional
from flask_login import UserMixin


# ============================================================
# ХРАНИЛИЩЕ ДАННЫХ (Pickle)
# ============================================================
class PickleStorage:
    """Хранилище данных в pickle-файле"""
    def __init__(self, filename: str = 'cinema.db'):
        self.filename = filename
        self._data: Dict = {}
        self._init_defaults()
        self.load()

    def _init_defaults(self):
        self._data = {
            'users': {},
            'subs': {},
            'wallets': {},
            'reviews': {},
            'next_uid': 1,
            'next_sid': 1,
            'next_rid': 1,
            'favorites': {},
            'next_fid': 1,
            'devices': {},
            'next_did': 1
        }

    def load(self):
        try:
            with open(self.filename, 'rb') as f:
                loaded = pickle.load(f)
                for key in self._data:
                    if key in loaded:
                        self._data[key] = loaded[key]
        except (FileNotFoundError, EOFError):
            pass

    def save(self):
        with open(self.filename, 'wb') as f:
            pickle.dump(self._data, f)

    @property
    def users(self) -> Dict:
        return self._data['users']

    @property
    def subs(self) -> Dict:
        return self._data['subs']

    @property
    def wallets(self) -> Dict:
        return self._data['wallets']

    @property
    def reviews(self) -> Dict:
        return self._data['reviews']

    @property
    def favorites(self) -> Dict:
        return self._data['favorites']

    @property
    def devices(self) -> Dict:
        return self._data['devices']

    @property
    def next_uid(self) -> int:
        return self._data['next_uid']

    @next_uid.setter
    def next_uid(self, val: int):
        self._data['next_uid'] = val

    @property
    def next_sid(self) -> int:
        return self._data['next_sid']

    @next_sid.setter
    def next_sid(self, val: int):
        self._data['next_sid'] = val

    @property
    def next_rid(self) -> int:
        return self._data['next_rid']

    @next_rid.setter
    def next_rid(self, val: int):
        self._data['next_rid'] = val

    @property
    def next_fid(self) -> int:
        return self._data['next_fid']

    @next_fid.setter
    def next_fid(self, val: int):
        self._data['next_fid'] = val

    @property
    def next_did(self) -> int:
        return self._data['next_did']

    @next_did.setter
    def next_did(self, val: int):
        self._data['next_did'] = val


storage = PickleStorage('cinema.db')


# ============================================================
# МОДЕЛИ ДАННЫХ
# ============================================================
@dataclass
class User(UserMixin):
    """Пользователь"""
    id: int = 0
    login: str = ""
    password: str = ""
    email: str = ""
    name: str = ""
    gender: str = ""
    birth_date: str = ""
    created: datetime = None

    def __post_init__(self):
        if not self.created:
            self.created = datetime.now()

    def to_dict(self) -> Dict:
        return {
            'id': self.id, 'login': self.login, 'password': self.password,
            'email': self.email, 'name': self.name, 'gender': self.gender,
            'birth_date': self.birth_date, 'created': self.created
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'User':
        return cls(
            id=data.get('id', 0), login=data.get('login', ''),
            password=data.get('password', ''), email=data.get('email', ''),
            name=data.get('name', ''), gender=data.get('gender', ''),
            birth_date=data.get('birth_date', ''), created=data.get('created', datetime.now())
        )


@dataclass
class Wallet:
    """Кошелёк пользователя"""
    user_id: int = 0
    balance: float = 0.0
    history: list = None

    def __post_init__(self):
        if self.history is None:
            self.history = []

    def add(self, amount: float) -> bool:
        """Пополнение баланса"""
        if amount >= 1:
            self.balance += amount
            self.history.append({
                'date': datetime.now().strftime('%d.%m.%Y %H:%M'),
                'type': 'deposit', 'amount': amount
            })
            return True
        return False

    def pay(self, amount: float) -> bool:
        """Списание средств"""
        if self.balance >= amount:
            self.balance -= amount
            self.history.append({
                'date': datetime.now().strftime('%d.%m.%Y %H:%M'),
                'type': 'withdraw', 'amount': amount
            })
            return True
        return False

    def to_dict(self) -> Dict:
        return {'user_id': self.user_id, 'balance': self.balance, 'history': self.history}

    @classmethod
    def from_dict(cls, data: Dict) -> 'Wallet':
        return cls(
            user_id=data.get('user_id', 0),
            balance=data.get('balance', 0.0),
            history=data.get('history', [])
        )


@dataclass
class Sub:
    """Подписка"""
    PRICES = {"basic": 199, "premium": 399, "family": 599}

    id: int = 0
    user_id: int = 0
    plan: str = "basic"
    devices: int = 1
    duration: int = 1
    price: float = 0.0
    created: datetime = None

    def __post_init__(self):
        if not self.created:
            self.created = datetime.now()
        if self.price == 0.0:
            self.price = self.PRICES.get(self.plan, 199) * self.devices

    def update(self, plan: str, devices: int):
        if plan in self.PRICES:
            self.plan = plan
        if devices > 0:
            self.devices = devices
        self.price = self.PRICES[self.plan] * self.devices

    def to_dict(self) -> Dict:
        return {
            'id': self.id, 'user_id': self.user_id, 'plan': self.plan,
            'devices': self.devices, 'price': self.price, 'created': self.created
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Sub':
        return cls(
            id=data.get('id', 0), user_id=data.get('user_id', 0),
            plan=data.get('plan', 'basic'), devices=data.get('devices', 1),
            price=data.get('price', 0.0), created=data.get('created', datetime.now())
        )


@dataclass
class Review:
    """Отзыв"""
    id: int = 0
    user_id: int = 0
    user_name: str = ""
    movie: str = ""
    text: str = ""
    pros: str = ""
    cons: str = ""
    rating: float = 0.0
    created: datetime = None

    def __post_init__(self):
        if not self.created:
            self.created = datetime.now()

    def to_dict(self) -> Dict:
        return {
            'id': self.id, 'user_id': self.user_id, 'user_name': self.user_name,
            'movie': self.movie, 'text': self.text, 'pros': self.pros,
            'cons': self.cons, 'rating': self.rating, 'created': self.created
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Review':
        return cls(
            id=data.get('id', 0), user_id=data.get('user_id', 0),
            user_name=data.get('user_name', ''), movie=data.get('movie', ''),
            text=data.get('text', ''), pros=data.get('pros', ''),
            cons=data.get('cons', ''), rating=data.get('rating', 0.0),
            created=data.get('created', datetime.now())
        )


@dataclass
class Favorite:
    """Избранное"""
    id: int = 0
    user_id: int = 0
    movie: str = ""
    comment: str = ""
    created: datetime = None

    def __post_init__(self):
        if not self.created:
            self.created = datetime.now()

    def to_dict(self) -> Dict:
        return {
            'id': self.id, 'user_id': self.user_id,
            'movie': self.movie, 'comment': self.comment, 'created': self.created
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Favorite':
        return cls(
            id=data.get('id', 0), user_id=data.get('user_id', 0),
            movie=data.get('movie', ''), comment=data.get('comment', ''),
            created=data.get('created', datetime.now())
        )


@dataclass
class Device:
    """Устройство"""
    id: int = 0
    user_id: int = 0
    name: str = ""
    ip: str = ""
    is_current: bool = False
    created: datetime = None

    def __post_init__(self):
        if not self.created:
            self.created = datetime.now()

    def to_dict(self) -> Dict:
        return {
            'id': self.id, 'user_id': self.user_id, 'name': self.name,
            'ip': self.ip, 'is_current': self.is_current, 'created': self.created
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'Device':
        return cls(
            id=data.get('id', 0), user_id=data.get('user_id', 0),
            name=data.get('name', ''), ip=data.get('ip', ''),
            is_current=data.get('is_current', False), created=data.get('created', datetime.now())
        )


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ДЛЯ РАБОТЫ С ДАННЫМИ
# ============================================================
def get_user_by_id(user_id: int) -> Optional[User]:
    """Получить пользователя по ID"""
    data = storage.users.get(user_id)
    return User.from_dict(data) if data else None


def get_user_by_login(login: str) -> Optional[User]:
    """Получить пользователя по логину"""
    for u in storage.users.values():
        if u['login'] == login:
            return User.from_dict(u)
    return None


def get_wallet(user_id: int) -> Wallet:
    """Получить кошелёк пользователя"""
    data = storage.wallets.get(user_id)
    if data:
        if 'history' not in data:
            data['history'] = []
        return Wallet.from_dict(data)
    return Wallet(user_id=user_id)


def get_user_subs(user_id: int) -> list:
    """Получить подписки пользователя"""
    return [Sub.from_dict(s) for s in storage.subs.values() if s['user_id'] == user_id]


def get_user_reviews(user_id: int) -> list:
    """Получить отзывы пользователя"""
    return [Review.from_dict(r) for r in storage.reviews.values() if r['user_id'] == user_id]


def get_all_reviews() -> list:
    """Получить все отзывы"""
    return [Review.from_dict(r) for r in storage.reviews.values()]


def get_review_by_id(review_id: int) -> Optional[Review]:
    """Получить отзыв по ID"""
    data = storage.reviews.get(review_id)
    return Review.from_dict(data) if data else None


def get_user_favorites(user_id: int) -> list:
    """Получить избранное пользователя"""
    return [Favorite.from_dict(f) for f in storage.favorites.values() if f['user_id'] == user_id]


def get_favorite_by_id(fav_id: int) -> Optional[Favorite]:
    """Получить запись избранного по ID"""
    data = storage.favorites.get(fav_id)
    return Favorite.from_dict(data) if data else None


def get_user_devices(user_id: int) -> list:
    """Получить устройства пользователя"""
    return [Device.from_dict(d) for d in storage.devices.values() if d['user_id'] == user_id]


def get_device_by_id(device_id: int) -> Optional[Device]:
    """Получить устройство по ID"""
    data = storage.devices.get(device_id)
    return Device.from_dict(data) if data else None