from django.contrib import admin
from import_export.admin import ExportMixin
from import_export.formats.base_formats import XLSX
from simple_history.admin import SimpleHistoryAdmin

from .models import Category, Favorite, Occasion, Order, OrderItem, OrderStatus, Product, Profile, Role
from .resources import OrderResource, ProductResource


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'phone', 'created_at']
    list_filter = ['role']
    search_fields = ['user__username', 'phone']
    raw_id_fields = ['user']
    readonly_fields = ['created_at']


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug']
    search_fields = ['name']
    prepopulated_fields = {'slug': ['name']}


@admin.register(Occasion)
class OccasionAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


@admin.register(Product)
class ProductAdmin(ExportMixin, SimpleHistoryAdmin):
    resource_classes = [ProductResource]
    formats = [XLSX]
    history_list_display = ['price', 'status']
    list_display = ['emoji', 'name', 'category', 'price', 'status', 'occasions_list', 'created_at']
    list_display_links = ['emoji', 'name']
    list_filter = ['status', 'category', 'occasions']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ['name']}
    date_hierarchy = 'created_at'
    filter_horizontal = ['occasions']
    raw_id_fields = ['created_by', 'updated_by']
    readonly_fields = ['created_at', 'updated_at']

    @admin.display(description='Поводы')
    def occasions_list(self, obj):
        return ', '.join(o.name for o in obj.occasions.all())


@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'product', 'added_at']
    list_filter = ['added_at']
    search_fields = ['user__username', 'product__name']
    raw_id_fields = ['user', 'product']
    readonly_fields = ['added_at']


@admin.register(OrderStatus)
class OrderStatusAdmin(admin.ModelAdmin):
    list_display = ['name']
    search_fields = ['name']


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1
    raw_id_fields = ['product']


@admin.register(Order)
class OrderAdmin(ExportMixin, SimpleHistoryAdmin):
    resource_classes = [OrderResource]
    formats = [XLSX]
    history_list_display = ['status', 'total']
    list_display = ['__str__', 'recipient_name', 'user', 'status', 'delivery_date', 'items_count', 'total']
    list_display_links = ['__str__', 'recipient_name']
    list_filter = ['status', 'delivery_date']
    search_fields = ['recipient_name', 'address']
    date_hierarchy = 'delivery_date'
    raw_id_fields = ['user', 'updated_by']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [OrderItemInline]

    def items_count(self, obj):
        return obj.items.count()
    items_count.short_description = 'Позиций в заказе'


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product', 'quantity', 'price']
    list_filter = ['order__status']
    search_fields = ['product__name']
    raw_id_fields = ['order', 'product']
