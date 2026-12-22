def favorites(request):
    if request.user.is_authenticated:
        return {'fav_ids': set(request.user.favorites.values_list('product_id', flat=True))}
    return {'fav_ids': set()}
