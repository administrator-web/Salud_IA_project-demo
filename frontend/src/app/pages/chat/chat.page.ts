import { Component } from '@angular/core';
import { AsyncPipe, NgIf } from '@angular/common';
import { RouterLink } from '@angular/router';
import { AuthService } from '../../core/auth.service';
import { environment } from '../../../environments/environment';

@Component({
  selector: 'app-chat-page',
  standalone: true,
  imports: [NgIf, AsyncPipe, RouterLink],
  templateUrl: './chat.page.html'
})
export class ChatPageComponent {
  readonly allowLocalChat = !environment.chatFunctionUrl || environment.chatFunctionUrl.includes('YOUR_PROJECT');

  constructor(public auth: AuthService) {
    if (typeof window !== 'undefined') {
      (window as { SALUD_IA_SYSTEM_PROMPT?: string }).SALUD_IA_SYSTEM_PROMPT =
        'Habla con tono preventivo nicaragüense, empático y claro. No diagnostiques ni recetes. Prioriza orientación comunitaria y derivación responsable.';
    }
  }
}
