from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils.text import slugify
from ckeditor.fields import RichTextField
from taggit.managers import TaggableManager
from io import BytesIO
from PIL import Image
from django.core.files.base import ContentFile
import os


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Post(models.Model):
    STATUS_CHOICES = (('draft', 'Draft'), ('published', 'Published'))

    title = models.CharField(max_length=250)
    slug = models.SlugField(max_length=260, unique=True, blank=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='posts')
    tags = TaggableManager(blank=True)
    content = RichTextField()
    featured_image = models.ImageField(upload_to='posts/%Y/%m/%d/', null=True, blank=True)
    thumbnail = models.ImageField(upload_to='posts/thumbnails/%Y/%m/%d/', null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('post_detail', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        # create slug if not present
        if not self.slug:
            base = slugify(self.title)
            slug = base
            num = 1
            while Post.objects.filter(slug=slug).exists():
                slug = f"{base}-{num}"
                num += 1
            self.slug = slug

        super().save(*args, **kwargs)

        # generate thumbnail after saving if an image exists
        if self.featured_image and not self.thumbnail:
            try:
                img = Image.open(self.featured_image.path)
                img.convert('RGB')
                img.thumbnail((600, 400))

                thumb_io = BytesIO()
                img.save(thumb_io, format='JPEG', quality=85)
                thumb_name = os.path.basename(self.featured_image.name)
                thumb_name = f"thumb_{thumb_name.split('/')[-1].split('\\\\')[-1]}"

                self.thumbnail.save(thumb_name, ContentFile(thumb_io.getvalue()), save=False)
                super().save(update_fields=['thumbnail'])
            except Exception:
                # in dev it's okay to silently fail; in prod log the exception
                pass


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments')
    name = models.CharField(max_length=80)
    email = models.EmailField()
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    approved = models.BooleanField(default=False)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return f"Comment by {self.name} on {self.post}"