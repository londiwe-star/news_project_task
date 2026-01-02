from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import CustomUser, Article

class CustomUserCreationForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = CustomUser
        fields = (
            'username', 'email', 'first_name', 'last_name',
            'role',
        )
    role = forms.ChoiceField(choices=CustomUser.ROLE_CHOICES, label='Role')

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data.get('email')
        user.role = self.cleaned_data.get('role')
        if commit:
            user.save()
        return user


class ArticleForm(forms.ModelForm):
    class Meta:
        model = Article
        fields = ['title', 'content', 'publisher', 'featured_image']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'input', 'placeholder': 'Article title'}),
            'content': forms.Textarea(attrs={'rows': 10, 'class': 'input', 'placeholder': 'Write your content...'}),
        }

