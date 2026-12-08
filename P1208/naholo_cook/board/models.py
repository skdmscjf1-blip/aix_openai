from django.db import models
from cook.models import FridgePhoto,Recipe

class Board(models.Model):

    fridge_photo = models.ForeignKey(FridgePhoto, on_delete=models.CASCADE)
    btitle = models.CharField(max_length=200)
    bcontent = models.TextField()
    date = models.DateTimeField(auto_now=True,blank=True)

    recipe1 = models.ForeignKey(Recipe,on_delete=models.SET_NULL, null=True,blank=True,related_name='board_recipe1')
    recipe2 = models.ForeignKey(Recipe,on_delete=models.SET_NULL, null=True,blank=True,related_name='board_recipe2')

    def __str__(self):
        return f'{self.FridgePhoto},{self.btitle},{self.bcontent},{self.date}'
