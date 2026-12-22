from django.utils import timezone
from import_export import resources
from import_export.fields import Field

from .models import Order, Product


class ProductResource(resources.ModelResource):
    name = Field(attribute='name', column_name='Название')
    category = Field(attribute='category__name', column_name='Категория')
    occasions = Field(column_name='Поводы')
    price = Field(attribute='price', column_name='Цена, ₽')
    status = Field(attribute='get_status_display', column_name='Статус')
    created_at = Field(column_name='Добавлен')

    class Meta:
        model = Product
        fields = ['name', 'category', 'occasions', 'price', 'status', 'created_at']

    def dehydrate_occasions(self, product):
        return ', '.join(o.name for o in product.occasions.all())

    def dehydrate_created_at(self, product):
        return timezone.localtime(product.created_at).strftime('%d.%m.%Y %H:%M')


class OrderResource(resources.ModelResource):
    number = Field(attribute='id', column_name='Номер')
    user = Field(attribute='user__username', column_name='Покупатель')
    recipient_name = Field(attribute='recipient_name', column_name='Получатель')
    address = Field(attribute='address', column_name='Адрес доставки')
    delivery_date = Field(column_name='Дата доставки')
    status = Field(attribute='status__name', column_name='Статус')
    items = Field(column_name='Состав заказа')
    total = Field(attribute='total', column_name='Сумма, ₽')

    class Meta:
        model = Order
        fields = ['number', 'user', 'recipient_name', 'address', 'delivery_date', 'status', 'items', 'total']

    def dehydrate_delivery_date(self, order):
        return timezone.localtime(order.delivery_date).strftime('%d.%m.%Y %H:%M')

    def dehydrate_items(self, order):
        return ', '.join(str(item) for item in order.items.all())
