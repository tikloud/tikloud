from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Project user model.

    Starting from a custom user model keeps it cheap to add fields later;
    swapping it after the first migration is notoriously painful.
    """
