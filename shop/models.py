from urllib.parse import quote

from django.conf import settings
from django.db import models
from django.urls import reverse
from simple_history.models import HistoricalRecords


class Role(models.Model):
    name = models.CharField('Название', max_length=50, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Роль'
        verbose_name_plural = 'Роли'

    def __str__(self):
        return self.name


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, models.CASCADE, related_name='profile', verbose_name='Пользователь')
    role = models.ForeignKey(Role, models.PROTECT, related_name='profiles', verbose_name='Роль')
    phone = models.CharField('Телефон', max_length=20, blank=True)
    created_at = models.DateTimeField('Дата регистрации', auto_now_add=True)

    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class Category(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)
    slug = models.SlugField('Слаг', max_length=100, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Occasion(models.Model):
    name = models.CharField('Название', max_length=100, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Повод'
        verbose_name_plural = 'Поводы'

    def __str__(self):
        return self.name


PHOTOS = [
    ('свадеб', ['Rose_hydrangea_calla_wedding_bouquet.jpg']),
    ('тюльпан', ['Tulp_R01.jpg', 'Purple_Tulip_-_Cesena,_Emilia_Romagna,_Italy_-_(crop).jpg']),
    ('пион', ['Paeonia_suffruticosa_red070503B.jpg', 'Paeonia_suffruticosa_white070503.jpg']),
    ('гортенз', ['Hortensie,_blau.jpg', 'Hydrangea_macrophylla_blooms_with_a_range_of_colors.jpg']),
    ('хризант', ['Chrysanthemum_morifolium_08NOV.jpg', 'Chrysanthemum_November_2007_Osaka_Japan.jpg']),
    ('лили', ["Lily_Lilium_'Citronella'_Flower.jpg", 'Formosa_lily,_Nagai_Park,_Osaka.jpg']),
    ('ромаш', ['Matricaria_chamomilla_flowers.jpg', "Leucanthemum_vulgare_'Filigran'_Flower_2200px.jpg"]),
    ('розов', ['Pink_rose_bloom_of_a_climbing_rose_at_Boreham,_Essex,_England_1.jpg']),
    ('роз', ['A_red_rose_in_Great_Waltham,_Essex,_England_01.JPG']),
]
DEFAULT_PHOTO = 'Rose_hydrangea_calla_wedding_bouquet.jpg'


class PublishedManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status=Product.Status.PUBLISHED)


class Product(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'DF', 'Черновик'
        PUBLISHED = 'PB', 'В продаже'

    category = models.ForeignKey(Category, models.PROTECT, related_name='products', verbose_name='Категория')
    name = models.CharField('Название', max_length=150)
    slug = models.SlugField('Слаг', max_length=150)
    description = models.TextField('Описание')
    price = models.DecimalField('Цена, ₽', max_digits=10, decimal_places=2)
    emoji = models.CharField('Смайлик', max_length=10, default='💐')
    image = models.ImageField('Фото', upload_to='products/', blank=True)
    occasions = models.ManyToManyField(Occasion, blank=True, related_name='products', verbose_name='Поводы')
    status = models.CharField('Статус', max_length=2, choices=Status, default=Status.DRAFT)
    created_at = models.DateTimeField('Добавлен', auto_now_add=True)
    updated_at = models.DateTimeField('Изменён', auto_now=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name='created_products', verbose_name='Кто добавил')
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, null=True, blank=True, related_name='updated_products', verbose_name='Кто изменил')

    objects = models.Manager()
    published = PublishedManager()
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at']
        indexes = [models.Index(fields=['-created_at'])]
        verbose_name = 'Букет'
        verbose_name_plural = 'Букеты'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('shop:product_detail', args=[self.id])

    @property
    def photo(self):
        if self.image:
            return self.image.url
        files = [DEFAULT_PHOTO]
        for text in (f'{self.name} {self.description}'.lower(), self.category.name.lower()):
            found = [files for key, files in PHOTOS if key in text]
            if found:
                files = found[0]
                break
        return 'https://commons.wikimedia.org/wiki/Special:FilePath/' + quote(files[self.pk % len(files)]) + '?width=500'


class Favorite(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.CASCADE, related_name='favorites', verbose_name='Покупатель')
    product = models.ForeignKey(Product, models.CASCADE, related_name='favorites', verbose_name='Букет')
    added_at = models.DateTimeField('Добавлен в избранное', auto_now_add=True)

    class Meta:
        verbose_name = 'Избранное'
        verbose_name_plural = 'Избранное'

    def __str__(self):
        return f'{self.user} — {self.product}'


class OrderStatus(models.Model):
    name = models.CharField('Название', max_length=50, unique=True)

    class Meta:
        verbose_name = 'Статус заказа'
        verbose_name_plural = 'Статусы заказов'

    def __str__(self):
        return self.name


class Order(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, models.PROTECT, related_name='orders', verbose_name='Покупатель')
    status = models.ForeignKey(OrderStatus, models.PROTECT, related_name='orders', verbose_name='Статус')
    recipient_name = models.CharField('Имя получателя', max_length=100)
    address = models.CharField('Адрес доставки', max_length=255)
    delivery_date = models.DateTimeField('Дата и время доставки')
    card_text = models.TextField('Текст открытки', blank=True)
    total = models.DecimalField('Сумма, ₽', max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField('Оформлен', auto_now_add=True)
    updated_at = models.DateTimeField('Изменён', auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, models.SET_NULL, null=True, blank=True, related_name='updated_orders', verbose_name='Кто изменил')
    history = HistoricalRecords()

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'

    def __str__(self):
        return f'Заказ №{self.id}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, models.CASCADE, related_name='items', verbose_name='Заказ')
    product = models.ForeignKey(Product, models.SET_NULL, null=True, blank=True, related_name='order_items', verbose_name='Букет')
    quantity = models.PositiveSmallIntegerField('Количество', default=1)
    price = models.DecimalField('Цена на момент заказа, ₽', max_digits=10, decimal_places=2)

    class Meta:
        verbose_name = 'Позиция заказа'
        verbose_name_plural = 'Состав заказа'

    def __str__(self):
        return f'{self.product or "Удалённый букет"} × {self.quantity}'
