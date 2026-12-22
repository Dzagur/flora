from datetime import timedelta
from decimal import Decimal

from django.db.models import Avg, Count, F, Min, OuterRef, Q, Subquery, Sum
from django.db.models.functions import Coalesce, TruncMonth
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.utils import timezone

from .forms import ProductForm
from .models import Category, Favorite, Occasion, Order, OrderItem, OrderStatus, Product, Profile


def home(request):
    now = timezone.localtime()
    published = Product.published.select_related('category')

    month_ago = timezone.now() - timedelta(days=30)
    likes = Favorite.objects.filter(product=OuterRef('pk')).values('product').annotate(n=Count('id')).values('n')
    hits = published.annotate(
        sold=Coalesce(Sum('order_items__quantity', filter=Q(order_items__order__created_at__gte=month_ago)
                          & ~Q(order_items__order__status__name='Отменён')), 0),
        likes=Coalesce(Subquery(likes), 0),
    ).annotate(score=F('sold') * 2 + F('likes')).order_by('-score', 'price')[:5]

    ids = list(published.filter(price__gte=3000).order_by('id').values_list('id', flat=True))
    bouquet = Product.published.get(pk=ids[now.toordinal() % len(ids)]) if ids else None
    if bouquet:
        bouquet.sale_price = (bouquet.price * Decimal('0.85')).quantize(Decimal('1'))
        bouquet.delivery = 'сегодня' if now.hour < 18 else 'завтра'

    context = {
        'hits': hits,
        'bouquet': bouquet,
        'new_products': published.order_by('-created_at')[:4],
        'categories': Category.objects.annotate(
            count=Count('products', filter=Q(products__status=Product.Status.PUBLISHED)),
            min_price=Min('products__price', filter=Q(products__status=Product.Status.PUBLISHED)),
        ).filter(count__gt=0).order_by('-count')[:6],
        'occasions': Occasion.objects.filter(products__status=Product.Status.PUBLISHED).distinct().order_by('name'),
        'stats': {
            'delivered': Order.objects.filter(status__name='Выполнен').count(),
            'customers': Profile.objects.filter(role__name='Покупатель').count(),
            'average': Order.objects.exclude(status__name='Отменён').aggregate(a=Avg('total'))['a'] or 0,
        },
    }
    if request.user.is_superuser:
        context['admin_stats'] = {
            'drafts': Product.objects.filter(status=Product.Status.DRAFT).count(),
            'new_orders': Order.objects.filter(status__name='Новый').count(),
            'cancelled': Order.objects.filter(status__name='Отменён').count(),
            'revenue': Order.objects.exclude(status__name='Отменён').aggregate(s=Sum('total'))['s'] or 0,
        }
    elif request.user.is_authenticated:
        context['my_orders'] = Order.objects.filter(user=request.user).select_related('status').order_by('-created_at')[:3]
    return render(request, 'shop/home.html', context)


def product_list(request):
    products = Product.published.select_related('category').prefetch_related('occasions')
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category')
    occasion = request.GET.get('occasion')
    sort = request.GET.get('sort', 'new')
    if query:
        products = products.filter(Q(name__icontains=query) | Q(description__icontains=query)
                                   | Q(category__name__icontains=query))
    if category:
        products = products.filter(category__slug=category)
    if occasion:
        products = products.filter(occasions__id=occasion)
    orders = {'new': '-created_at', 'cheap': 'price', 'expensive': '-price'}
    products = products.order_by(orders.get(sort, '-created_at'))
    context = {
        'products': products,
        'query': query,
        'sort': sort,
        'categories': Category.objects.all(),
        'occasions': Occasion.objects.all(),
        'current_category': category,
        'current_occasion': occasion,
    }
    return render(request, 'shop/product/list.html', context)


def product_detail(request, id):
    products = Product.objects if request.user.is_staff else Product.published
    product = get_object_or_404(products.select_related('category', 'created_by', 'updated_by'), id=id)
    items = OrderItem.objects.filter(product=product).select_related('order__status', 'order__user')
    context = {
        'product': product,
        'sales': items.exclude(order__status__name='Отменён').aggregate(sold=Sum('quantity'), orders=Count('order', distinct=True)),
        'recent_items': items.order_by('-order__created_at')[:5],
        'likes': product.favorites.count(),
        'history': product.history.select_related('history_user')[:5],
    }
    return render(request, 'shop/product/detail.html', context)


def staff_required(view):
    @login_required
    def wrapper(request, *args, **kwargs):
        if not request.user.is_staff:
            raise PermissionDenied
        return view(request, *args, **kwargs)
    return wrapper


@staff_required
def product_manage(request):
    products = Product.objects.select_related('category')
    query = request.GET.get('q', '').strip()
    if query:
        products = products.filter(name__icontains=query)
    return render(request, 'shop/product/manage.html', {'products': products, 'query': query})


@staff_required
def product_create(request):
    form = ProductForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        product = form.save(commit=False)
        product.slug = 'buket-new'
        product.created_by = request.user
        product.save()
        form.save_m2m()
        product.slug = f'buket-{product.id}'
        product.save(update_fields=['slug'])
        messages.success(request, f'Букет «{product.name}» добавлен.')
        return redirect(product)
    return render(request, 'shop/product/form.html', {'form': form, 'title': 'Новый букет'})


@staff_required
def product_edit(request, id):
    product = get_object_or_404(Product, id=id)
    form = ProductForm(request.POST or None, request.FILES or None, instance=product)
    if form.is_valid():
        product = form.save(commit=False)
        product.updated_by = request.user
        product.save()
        form.save_m2m()
        messages.success(request, f'Изменения в букете «{product.name}» сохранены.')
        return redirect(product)
    return render(request, 'shop/product/form.html', {'form': form, 'title': f'Редактирование: {product.name}', 'product': product})


@staff_required
def product_delete(request, id):
    product = get_object_or_404(Product, id=id)
    orders = product.order_items.count()
    if request.method == 'POST':
        if orders:
            product.status = Product.Status.DRAFT
            product.updated_by = request.user
            product.save()
            messages.warning(request, f'Букет «{product.name}» есть в заказах, поэтому его нельзя удалить. Он снят с продажи.')
        else:
            name = product.name
            product.delete()
            messages.success(request, f'Букет «{name}» удалён.')
        return redirect('shop:product_manage')
    return render(request, 'shop/product/confirm_delete.html', {'product': product, 'orders': orders})


@login_required
def dashboard(request):
    if not request.user.is_superuser:
        raise PermissionDenied
    bins = [(0, 3000), (3000, 5000), (5000, 7000), (7000, 100000)]
    chart_data = {
        'labels': ['до 3 000 ₽', '3 000–4 999 ₽', '5 000–6 999 ₽', 'от 7 000 ₽'],
        'counts': [Product.published.filter(price__gte=low, price__lt=high).count() for low, high in bins],
    }
    context = {
        'products': Product.published.count(),
        'categories': Category.objects.count(),
        'chart_data': chart_data,
    }
    return render(request, 'shop/dashboard.html', context)


def template_demo(request):
    context = {
        'products': Product.published.select_related('category')[:6],
        'empty_list': [],
        'title': 'возможности шаблонизатора django',
        'long_text': 'Свежие цветы каждый день. Соберём букет за час и доставим по адресу с открыткой и фото перед отправкой.',
        'price': 12345.678,
        'created': timezone.now(),
        'tags': ['розы', 'тюльпаны', 'пионы'],
        'html': '<b>жирный текст</b>',
        'nothing': None,
        'stock': 0,
        'icons': ['flower1', 'flower2', 'flower3', 'heart-fill', 'cart3', 'bag-check',
                  'gift', 'truck', 'telephone', 'geo-alt', 'star-fill', 'search'],
    }
    return render(request, 'shop/template_demo.html', context)


@login_required
def favorites(request):
    products = Product.published.filter(favorites__user=request.user).select_related('category')
    return render(request, 'shop/favorites.html', {'products': products})


@login_required
@require_POST
def favorite_toggle(request, id):
    product = get_object_or_404(Product.published, id=id)
    favorite, created = Favorite.objects.get_or_create(user=request.user, product=product)
    if not created:
        favorite.delete()
    return redirect(request.POST.get('next') or 'shop:favorites')
