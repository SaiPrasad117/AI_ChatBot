from django.db import models


class Product(models.Model):
    # Product basic details
    name = models.CharField(max_length=200)
    category = models.CharField(max_length=100)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2)

    # Search and cultural data
    tags = models.TextField(blank=True)
    cultural_story = models.TextField(blank=True)

    # Stock and availability
    stock = models.PositiveIntegerField(default=0)
    is_available = models.BooleanField(default=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class ChatMessage(models.Model):
    # Same browser/user chat session
    session_id = models.CharField(max_length=64, db_index=True, default="default")

    # User and bot messages
    user_message = models.TextField()
    bot_response = models.TextField()

    # Language, type, intent
    language = models.CharField(max_length=20)
    chat_type = models.CharField(max_length=20)
    intent = models.CharField(max_length=50, default="general")

    # IMPORTANT: remembers last product/topic for follow-up questions
    current_topic = models.CharField(max_length=200, blank=True, default="")

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.user_message[:50]