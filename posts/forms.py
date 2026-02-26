from django import forms
from .models import Post, Comment


class PostCreateForm(forms.ModelForm):
    images = forms.FileField(
        widget=forms.ClearableFileInput(attrs={
            'class': 'form-control',
            'accept': 'image/*',
        }),
        required=True,
        label='Select Photo(s)'
    )

    class Meta:
        model = Post
        fields = ['caption', 'location']
        widgets = {
            'caption': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Write a caption...',
                'maxlength': 2200,
            }),
            'location': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Add location',
            }),
        }


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['text']
        widgets = {
            'text': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Add a comment...',
                'autocomplete': 'off',
            }),
        }
        labels = {'text': ''}
