from django.db import models



class Bag(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='bags/')
    stock = models.PositiveIntegerField()
    image_angle1 = models.ImageField(upload_to='bags/', blank=True, null=True)
    image_angle2 = models.ImageField(upload_to='bags/', blank=True, null=True)
    image_in_use = models.ImageField(upload_to='bags/', blank=True, null=True)
    

    def __str__(self):
        return self.name


class Order(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    total = models.DecimalField(max_digits=10, decimal_places=2, default=0.00) 

    def __str__(self):
        return f'Order {self.id}'

class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    bag = models.ForeignKey(Bag, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2, default=0.00)  # Définir une valeur par défaut


    def __str__(self):
        return f'{self.quantity} x {self.bag.name}'

    def get_total_price(self):
        return self.quantity * self.price