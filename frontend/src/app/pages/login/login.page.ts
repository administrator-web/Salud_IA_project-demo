import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { NgIf } from '@angular/common';
import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-login-page',
  standalone: true,
  imports: [FormsModule, RouterLink, NgIf],
  templateUrl: './login.page.html'
})
export class LoginPageComponent {
  email = '';
  password = '';
  error = '';
  loading = false;

  constructor(private auth: AuthService, private router: Router) {}

  submit() {
    this.error = '';
    this.loading = true;

    this.auth.signIn(this.email, this.password).subscribe(({ error }) => {
      this.loading = false;
      if (error) {
        this.error = error.message;
        return;
      }
      this.router.navigateByUrl('/');
    });
  }
}
