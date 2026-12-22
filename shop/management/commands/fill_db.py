import random
from datetime import timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone
from faker import Faker

from shop.models import Category, Favorite, Occasion, Order, OrderItem, OrderStatus, Product, Profile, Role

FLOWERS = ['роз', 'тюльпанов', 'пионов', 'хризантем', 'эустом', 'гортензий', 'ромашек', 'лилий']
NAMES = ['Нежность', 'Рассвет', 'Комплимент', 'Весна', 'Улыбка', 'Признание', 'Лето', 'Каприз',
         'Мечта', 'Облако', 'Праздник', 'Акварель', 'Вдохновение', 'Ассорти', 'Сюрприз']
EMOJI = ['💐', '🌹', '🌷', '🌸', '🌼', '🌻', '🌺', '🎁', '🧺']
EXTRAS = ['атласная лента и открытка', 'эвкалипт и крафтовая упаковка', 'зелень и фетровая упаковка',
          'шляпная коробка', 'плетёная корзина', 'брендированная лента', 'сезонная зелень и открытка']
CARDS = ['С днём рождения!', 'Люблю тебя', 'Спасибо за всё', 'Поздравляю!', 'Прости меня',
         'С праздником!', 'Просто так ❤', 'Удачи на экзамене']
ROLES = ['Администратор', 'Покупатель', 'Флорист', 'Курьер', 'Менеджер', 'Бухгалтер',
         'Оператор', 'Контент-менеджер', 'Кладовщик', 'Маркетолог']
CATEGORIES = [('Пионы', 'peonies'), ('Хризантемы', 'chrysanthemums'), ('Лилии', 'lilies'),
              ('Гортензии', 'hydrangeas'), ('Монобукеты', 'mono'), ('Свадебные', 'wedding'),
              ('Сухоцветы', 'dried')]
OCCASIONS = ['Юбилей', 'Выпускной', '14 февраля', 'Рождение ребёнка', 'Извинение', 'Корпоратив']
STATUSES = {'Новый': 3, 'Ожидает оплаты': 2, 'Оплачен': 2, 'Собирается': 3, 'Готов к выдаче': 1,
            'Передан курьеру': 2, 'Доставляется': 3, 'Выполнен': 30, 'Отменён': 3, 'Возврат': 1}


class Command(BaseCommand):
    help = 'Заполняет базу тестовыми данными с помощью Faker'

    def add_arguments(self, parser):
        parser.add_argument('--users', type=int, default=15)
        parser.add_argument('--products', type=int, default=30)
        parser.add_argument('--orders', type=int, default=120)

    def handle(self, *args, **options):
        fake = Faker('ru_RU')
        Faker.seed(42)
        random.seed(42)
        tz = timezone.get_current_timezone()
        admin = User.objects.filter(is_superuser=True).first()

        for name in ROLES:
            Role.objects.get_or_create(name=name)
        for name in OCCASIONS:
            Occasion.objects.get_or_create(name=name)
        for name in STATUSES:
            OrderStatus.objects.get_or_create(name=name)
        buyer = Role.objects.get(name='Покупатель')
        users = []
        for _ in range(options['users']):
            user = User.objects.create_user(
                username=fake.unique.user_name(),
                email=fake.unique.email(),
                password='flora12345',
                first_name=fake.first_name(),
                last_name=fake.last_name(),
            )
            Profile.objects.create(user=user, role=buyer, phone=fake.phone_number())
            users.append(user)

        for name, slug in CATEGORIES:
            Category.objects.get_or_create(name=name, slug=slug)
        categories = list(Category.objects.all())
        occasions = list(Occasion.objects.all())

        products = []
        for i in range(options['products']):
            count = random.choice([7, 9, 11, 15, 21, 25, 35, 51])
            product = Product.objects.create(
                category=random.choice(categories),
                name=f'{random.choice(NAMES)} {fake.unique.random_int(100, 999)}',
                slug=f'buket-{i + 1}',
                description=f'{count} {random.choice(FLOWERS)}, {random.choice(EXTRAS)}. Высота {random.choice([40, 50, 60, 70])} см.',
                price=random.randrange(1490, 9990, 100),
                emoji=random.choice(EMOJI),
                status=random.choices(['PB', 'DF'], weights=[85, 15])[0],
                created_by=admin,
            )
            product.occasions.set(random.sample(occasions, k=random.randint(1, 2)))
            created = fake.date_time_between(start_date='-180d', end_date='-30d', tzinfo=tz)
            Product.objects.filter(pk=product.pk).update(created_at=created)
            products.append(product)

        statuses = list(OrderStatus.objects.filter(name__in=STATUSES))
        weights = [STATUSES[status.name] for status in statuses]
        for _ in range(options['orders']):
            chosen = random.sample(products, k=random.randint(1, 3))
            items = [(product, random.randint(1, 3)) for product in chosen]
            created = fake.date_time_between(start_date='-180d', end_date='now', tzinfo=tz)
            order = Order.objects.create(
                user=random.choice(users),
                status=random.choices(statuses, weights=weights)[0],
                recipient_name=fake.name(),
                address=fake.address().replace('\n', ', '),
                delivery_date=created + timedelta(days=random.randint(1, 3)),
                card_text=random.choice(CARDS) if random.random() < 0.6 else '',
                total=sum(product.price * quantity for product, quantity in items),
            )
            for product, quantity in items:
                OrderItem.objects.create(order=order, product=product, quantity=quantity, price=product.price)
            Order.objects.filter(pk=order.pk).update(created_at=created, updated_at=created)

        for user in users:
            for product in random.sample(products, k=random.randint(1, 5)):
                Favorite.objects.get_or_create(user=user, product=product)

        self.stdout.write(self.style.SUCCESS(
            f'Создано: {len(users)} покупателей, {len(products)} букетов, {options["orders"]} заказов'
        ))
