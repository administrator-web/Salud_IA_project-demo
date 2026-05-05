import { Component } from '@angular/core';
import { NgFor } from '@angular/common';

@Component({
  selector: 'app-campanas-page',
  standalone: true,
  imports: [NgFor],
  templateUrl: './campanas.page.html'
})
export class CampanasPageComponent {}
