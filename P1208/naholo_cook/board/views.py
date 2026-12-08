from django.shortcuts import render
from cook.models import FridgePhoto
from cook.models import Recipe
from board.models import Board
from django.shortcuts import render, get_object_or_404
from board.models import Board
from cook.models import Product
from cook.views import parse_names

def blist(request):

    qs = Board.objects.select_related('fridge_photo','recipe1','recipe2').order_by('-date')


    context = {'list':qs}
    return render (request,'blist.html',context)

def bview(request,id):

    qs = Board.objects.get(id=id)
    photo = qs.fridge_photo
    have = parse_names(photo.detected)
    recipes = [qs.recipe1,qs.recipe2]
    results = []

    for r in recipes : 
        if r is None:
            continue
        names = r.main_names
        match = [n for n in names if n in have]
        missing = [n for n in names if n not in have]
        rate = round(len(match) / len(names) * 100 if names else 0)

        results.append({ 'recipe': r,
            'rate': rate,
            'match': match,
            'missing': missing,
            'buyable': list(Product.objects.filter(
                kind='ingredient',
                ingredient__in=missing
            )),
            'mealkit': r.mealkits.first()
        })

    context = {'board': qs,
        'photo': photo,
        'have': have,
        'have_text': ', '.join(have),
        'results': results}


    return render (request,'bview.html',context)
