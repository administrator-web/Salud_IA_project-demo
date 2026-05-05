import { Component } from '@angular/core';
import { AsyncPipe, NgIf } from '@angular/common';
import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-perfil-page',
  standalone: true,
  imports: [NgIf, AsyncPipe],
  templateUrl: './perfil.page.html'
})
export class PerfilPageComponent {
  constructor(public auth: AuthService) {}
}
