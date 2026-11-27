from django import forms

class NewsletterForm(forms.Form):
    email = forms.EmailField(label='Votre Email', max_length=100)

