import { Component } from '@angular/core';
import { AsyncPipe, NgFor, NgIf } from '@angular/common';
import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-ferias-page',
  standalone: true,
  imports: [NgIf, NgFor, AsyncPipe],
  templateUrl: './ferias.page.html'
})
export class FeriasPageComponent {
  ferias = [
    {
      title: 'Jornada integral de vacunación',
      dateLabel: '15 Abril 2026',
      location: 'Centro de Salud Masatepe',
      detail: 'Vacunación, toma de presión y orientación preventiva.',
      image: '/assets/img/slide24.jpeg'
    },
    {
      title: 'Feria comunitaria de bienestar',
      dateLabel: '21 Abril 2026',
      location: 'SILAIS Managua',
      detail: 'Chequeos generales y charlas de prevención.',
      image: '/assets/img/slide30.jpg'
    }
  ];

  constructor(public auth: AuthService) {}
}
