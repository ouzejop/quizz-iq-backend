from django.db import models


class Question(models.Model):
    type = models.CharField(max_length=50)
    question = models.TextField()
    choices = models.JSONField()
    answer = models.CharField(max_length=100)
    difficulty = models.CharField(max_length=20, default="medium")
    category = models.CharField(max_length=20)
    image = models.ImageField(upload_to='questions/', null=True, blank=True)
    def __str__(self):
        return self.question[:30]
    
