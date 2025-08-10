import os
import django

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'blogproject.settings')
django.setup()

from django.contrib.auth.models import User
from blog.models import Category, Post

# Create a user
u, _ = User.objects.get_or_create(username='alice', defaults={'email': 'alice@example.com'})
if not u.has_usable_password():
    u.set_password('password')
    u.is_active = True
    u.save()

# Create a category
cat, _ = Category.objects.get_or_create(name='General')

# Create a sample post
p = Post.objects.create(
    title='Hello World',
    author=u,
    category=cat,
    content='<p>This is your first post. Use CKEditor to edit it.</p>',
    status='published'
)
p.tags.add('intro', 'welcome')

print('✅ Created sample post:', p.title)
