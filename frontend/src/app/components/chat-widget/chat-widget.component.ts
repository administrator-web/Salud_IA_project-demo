import { Component } from '@angular/core';
import { AsyncPipe, NgIf } from '@angular/common';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-chat-widget',
  standalone: true,
  imports: [AsyncPipe, NgIf, RouterLink],
  templateUrl: './chat-widget.component.html'
})
export class ChatWidgetComponent {
  readonly allowLocalChat = !environment.chatFunctionUrl || environment.chatFunctionUrl.includes('YOUR_PROJECT');

  constructor(public auth: AuthService) {}

  getDisplayName(user: { email?: string | null; user_metadata?: Record<string, unknown> } | null) {
    if (!user) return 'Visitante';
    const meta = user.user_metadata || {};
    const name = (meta['full_name'] || meta['name']) as string | undefined;
    if (name && name.trim()) return name;
    return user.email || 'Usuario';
  }
}
