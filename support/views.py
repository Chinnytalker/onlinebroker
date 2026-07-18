"""Trader-facing support endpoints powering the floating chat widget."""

from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import SupportMessage, SupportThread

MAX_LEN = 2000


def _thread_for(user) -> SupportThread:
    thread, _ = SupportThread.objects.get_or_create(user=user)
    return thread


@login_required
def thread_json(request):
    """Return the current user's conversation and unread count.

    Pass ``?seen=1`` (sent while the panel is open) to mark staff replies read.
    """
    thread = _thread_for(request.user)
    if request.GET.get('seen'):
        thread.user_last_seen = timezone.now()
        thread.save(update_fields=['user_last_seen'])

    messages = [
        {
            'staff': m.is_staff_reply,
            'body': m.body,
            'at': timezone.localtime(m.created_at).strftime('%b %d, %H:%M'),
        }
        for m in thread.messages.all()
    ]
    return JsonResponse({
        'messages': messages,
        'unread': thread.unread_for_user(),
        'status': thread.status,
    })


@login_required
@require_POST
def send_message(request):
    body = (request.POST.get('body') or '').strip()
    if not body:
        return JsonResponse({'ok': False, 'error': 'Message is empty.'}, status=400)

    thread = _thread_for(request.user)
    # A trader writing in re-opens a closed thread.
    if thread.status == SupportThread.Status.CLOSED:
        thread.status = SupportThread.Status.OPEN
    SupportMessage.objects.create(
        thread=thread, sender=request.user, is_staff_reply=False, body=body[:MAX_LEN],
    )
    thread.save()  # auto_now bumps updated_at
    return JsonResponse({'ok': True})
