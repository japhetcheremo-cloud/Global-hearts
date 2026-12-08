from django.conf import settings
from django.db import models
from django.db.models import Q


class Conversation(models.Model):
    """Canonical two-member private conversation thread."""

    user_one = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_as_one',
    )
    user_two = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='conversations_as_two',
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']
        constraints = [
            models.UniqueConstraint(fields=['user_one', 'user_two'], name='unique_conversation_pair'),
        ]

    def __str__(self):
        return f'Chat: {self.user_one.full_name} & {self.user_two.full_name}'

    def other_participant(self, user):
        return self.user_two if self.user_one_id == user.id else self.user_one

    def includes_user(self, user) -> bool:
        return user.id in (self.user_one_id, self.user_two_id)

    @classmethod
    def get_or_create_for_users(cls, user_a, user_b):
        if user_a.id == user_b.id:
            raise ValueError('Cannot start a conversation with yourself.')
        u1, u2 = (user_a, user_b) if user_a.id < user_b.id else (user_b, user_a)
        return cls.objects.get_or_create(user_one=u1, user_two=u2)

    @classmethod
    def for_user(cls, user):
        return cls.objects.filter(Q(user_one=user) | Q(user_two=user))


class Message(models.Model):
    """Individual private message inside a Conversation."""

    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='sent_messages')
    body = models.TextField()
    is_read = models.BooleanField(default=False, db_index=True)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

    def __str__(self):
        return f'From {self.sender.email} at {self.created_at:%Y-%m-%d %H:%M}'
