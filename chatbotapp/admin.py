# Django admin
from django.contrib import admin

# Import models
from .models import Product, ChatMessage


# Register product table
admin.site.register(Product)

# Register chat history table
admin.site.register(ChatMessage)