"""Authentication and profile forms."""

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .reference import COUNTRY_DEFAULTS, CURRENCY_CODES, DEFAULT_LANGUAGE, LANGUAGE_CODES

User = get_user_model()

_BASE_INPUT = {'class': 'form-control'}


class RegisterForm(UserCreationForm):
    """Sign-up form that collects the basic profile fields."""

    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=32, required=True)
    # ``list`` attributes wire these to <datalist>s in the template, so users
    # can either type freely or pick from suggestions.
    country = forms.CharField(
        max_length=64, required=True,
        widget=forms.TextInput(attrs={'list': 'country-list', 'autocomplete': 'off'}),
    )
    currency = forms.CharField(
        max_length=8, required=True, initial='USD',
        widget=forms.TextInput(attrs={'list': 'currency-list', 'autocomplete': 'off'}),
    )

    class Meta:
        model = User
        fields = (
            'first_name', 'last_name', 'username', 'email',
            'phone', 'country', 'currency', 'password1', 'password2',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update(_BASE_INPUT)

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email already exists.')
        return email

    def clean_currency(self):
        code = (self.cleaned_data.get('currency') or 'USD').strip().upper()
        if code not in CURRENCY_CODES:
            raise forms.ValidationError('Please choose a supported currency (e.g. USD, EUR, NGN).')
        return code

    def save(self, commit=True):
        user = super().save(commit=False)
        user.email = self.cleaned_data['email']
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        user.phone = self.cleaned_data.get('phone', '')
        user.country = self.cleaned_data.get('country', '')
        user.preferred_currency = self.cleaned_data.get('currency', 'USD')

        # Default the interface language from the chosen country when we can.
        _, default_lang = COUNTRY_DEFAULTS.get(user.country, ('', DEFAULT_LANGUAGE))
        user.preferred_language = default_lang if default_lang in LANGUAGE_CODES else DEFAULT_LANGUAGE

        if commit:
            user.save()
        return user


class EmailLoginForm(AuthenticationForm):
    """Login form themed to match the rest of the UI.

    ``AuthenticationForm`` labels the identifier field "username"; because our
    ``USERNAME_FIELD`` is the email address, we relabel it accordingly.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].label = 'Email or username'
        self.fields['username'].widget.attrs.update(
            {**_BASE_INPUT, 'autofocus': True, 'placeholder': 'you@example.com or username'}
        )
        self.fields['password'].widget.attrs.update(_BASE_INPUT)


class ProfileForm(forms.ModelForm):
    """Let a trader edit their own contact details and preferences."""

    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'phone', 'country', 'preferred_currency')
        labels = {'preferred_currency': 'Currency'}
        widgets = {
            'first_name': forms.TextInput(attrs=_BASE_INPUT),
            'last_name': forms.TextInput(attrs=_BASE_INPUT),
            'phone': forms.TextInput(attrs=_BASE_INPUT),
            'country': forms.TextInput(attrs={**_BASE_INPUT, 'list': 'country-list', 'autocomplete': 'off'}),
            'preferred_currency': forms.TextInput(attrs={**_BASE_INPUT, 'list': 'currency-list', 'autocomplete': 'off'}),
        }

    def clean_preferred_currency(self):
        code = (self.cleaned_data.get('preferred_currency') or 'USD').strip().upper()
        if code not in CURRENCY_CODES:
            raise forms.ValidationError('Please choose a supported currency (e.g. USD, EUR, NGN).')
        return code
