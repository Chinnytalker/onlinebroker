"""Authentication views: register, login, logout, profile."""

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView, LogoutView
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST

from .forms import EmailLoginForm, ProfileForm, RegisterForm
from .reference import CURRENCY_CODES, LANGUAGE_CODES


def register(request):
    if request.user.is_authenticated:
        return redirect('dashboard:home')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            # An empty wallet is created automatically via a post_save signal
            # (see wallet.signals); it is funded from the back office.
            # Multiple auth backends are configured, so name one explicitly.
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            messages.success(request, 'Welcome to Meridian. Your account is ready.')
            return redirect('dashboard:home')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


class EmailLoginView(LoginView):
    template_name = 'accounts/login.html'
    authentication_form = EmailLoginForm
    redirect_authenticated_user = True


class AppLogoutView(LogoutView):
    next_page = reverse_lazy('accounts:login')


@require_POST
def set_preferences(request):
    """Update language and/or currency from the navbar selectors."""
    lang = request.POST.get('language')
    currency = request.POST.get('currency')

    if lang in LANGUAGE_CODES:
        request.session['lang'] = lang
        if request.user.is_authenticated:
            request.user.preferred_language = lang
    if currency in CURRENCY_CODES:
        request.session['currency'] = currency
        if request.user.is_authenticated:
            request.user.preferred_currency = currency
            # Keep the wallet's denomination in step with the display currency.
            if hasattr(request.user, 'wallet'):
                request.user.wallet.currency = currency
                request.user.wallet.save(update_fields=['currency'])

    if request.user.is_authenticated:
        request.user.save(update_fields=['preferred_language', 'preferred_currency'])

    nxt = request.POST.get('next') or request.META.get('HTTP_REFERER') or '/'
    return redirect(nxt)


@login_required
def profile(request):
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated.')
            return redirect('accounts:profile')
    else:
        form = ProfileForm(instance=request.user)

    return render(request, 'accounts/profile.html', {'form': form})
