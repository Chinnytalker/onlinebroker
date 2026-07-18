"""Admin: browse support threads and reply to traders."""

from django import forms
from django.contrib import admin, messages
from django.shortcuts import redirect, render
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import SupportMessage, SupportThread


class ReplyForm(forms.Form):
    body = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 3, 'style': 'width:100%;', 'placeholder': 'Type your reply…'}),
        max_length=2000,
        label='Reply',
    )
    close_thread = forms.BooleanField(required=False, label='Mark thread as closed after replying')


@admin.register(SupportThread)
class SupportThreadAdmin(admin.ModelAdmin):
    list_display = ('user', 'status', 'unread_badge', 'message_total', 'updated_at', 'open_link')
    list_filter = ('status',)
    search_fields = ('user__username', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('user', 'status', 'created_at', 'updated_at', 'user_last_seen', 'staff_last_seen')

    @admin.display(description='Unread')
    def unread_badge(self, obj):
        n = obj.unread_for_staff()
        if n:
            return format_html('<b style="color:#c0392b;">● {} new</b>', n)
        return '—'

    @admin.display(description='Messages')
    def message_total(self, obj):
        return obj.messages.count()

    @admin.display(description='Conversation')
    def open_link(self, obj):
        url = reverse('admin:support_supportthread_conversation', args=[obj.pk])
        return format_html('<a class="button" href="{}">Open chat</a>', url)

    def get_urls(self):
        urls = super().get_urls()
        custom = [
            path(
                '<int:thread_id>/conversation/',
                self.admin_site.admin_view(self.conversation_view),
                name='support_supportthread_conversation',
            ),
        ]
        return custom + urls

    def conversation_view(self, request, thread_id):
        thread = self.get_object(request, thread_id)
        if thread is None:
            self.message_user(request, 'Thread not found.', level=messages.ERROR)
            return redirect('admin:support_supportthread_changelist')

        if request.method == 'POST':
            form = ReplyForm(request.POST)
            if form.is_valid():
                SupportMessage.objects.create(
                    thread=thread, sender=request.user, is_staff_reply=True,
                    body=form.cleaned_data['body'],
                )
                if form.cleaned_data['close_thread']:
                    thread.status = SupportThread.Status.CLOSED
                thread.staff_last_seen = timezone.now()
                thread.save()
                self.message_user(request, 'Reply sent.', level=messages.SUCCESS)
                return redirect('admin:support_supportthread_conversation', thread.pk)
        else:
            form = ReplyForm()

        # Opening the conversation marks the trader's messages as seen.
        thread.staff_last_seen = timezone.now()
        thread.save(update_fields=['staff_last_seen'])

        context = {
            **self.admin_site.each_context(request),
            'title': f'Conversation with {thread.user.display_name}',
            'thread': thread,
            'chat_messages': thread.messages.select_related('sender'),
            'form': form,
            'opts': self.model._meta,
        }
        return render(request, 'admin/support/conversation.html', context)


@admin.register(SupportMessage)
class SupportMessageAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'thread', 'is_staff_reply', 'sender', 'short_body')
    list_filter = ('is_staff_reply', 'created_at')
    search_fields = ('thread__user__username', 'thread__user__email', 'body')
    readonly_fields = ('thread', 'sender', 'is_staff_reply', 'body', 'created_at')

    @admin.display(description='Message')
    def short_body(self, obj):
        return (obj.body[:60] + '…') if len(obj.body) > 60 else obj.body

    def has_add_permission(self, request):
        return False
