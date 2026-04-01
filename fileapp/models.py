from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class File(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    file = models.FileField(upload_to='encrypted_files/')
    filename = models.CharField(max_length=255)
    upload_date = models.DateTimeField(default=timezone.now)
    file_hash = models.CharField(max_length=64)  # SHA-256 hash
    is_encrypted = models.BooleanField(default=True)

    def __str__(self):
        return self.filename

class FileShare(models.Model):
    file = models.ForeignKey(File, on_delete=models.CASCADE)
    shared_by = models.ForeignKey(User, related_name='shared_files', on_delete=models.CASCADE)
    shared_with = models.ForeignKey(User, related_name='received_files', on_delete=models.CASCADE)
    shared_date = models.DateTimeField(default=timezone.now)

    

    def __str__(self):
        return f"{self.file.filename} shared with {self.shared_with.username}"