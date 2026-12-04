from django import forms
from .models import Review


class ReviewForm(forms.ModelForm):

    class Meta:
        model = Review
        fields = ['name', 'rating', 'comment']
        labels = {
            'name': 'Your name',
            'rating': 'Rating (1 to 5)',
            'comment': 'Your review',
        }
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Name shown with your review'}),
            'rating': forms.NumberInput(attrs={'min': 1, 'max': 5}),
            'comment': forms.Textarea(attrs={'rows': 5, 'placeholder': 'What did you think?'}),
        }
 