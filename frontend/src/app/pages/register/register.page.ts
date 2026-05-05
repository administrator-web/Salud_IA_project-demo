import { Component } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { NgIf } from '@angular/common';
import { AuthService } from '../../core/auth.service';

@Component({
  selector: 'app-register-page',
  standalone: true,
  imports: [FormsModule, RouterLink, NgIf],
  templateUrl: './register.page.html'
})
export class RegisterPageComponent {
  loading = false;
  error = '';

  form = {
    cedula: '',
    username: '',
    firstName: '',
    lastName: '',
    email: '',
    password: '',
    password2: '',
    silais: '',
    tipoSangre: '',
    genero: '',
    municipio: '',
    telefono: '',
    fechaNac: '',
    peso: '',
    altura: '',
    direccion: ''
  };

  constructor(private auth: AuthService, private router: Router) {}

  submit() {
    this.error = '';
    if (this.form.password !== this.form.password2) {
      this.error = 'Las contraseñas no coinciden.';
      return;
    }

    this.loading = true;
    this.auth
      .signUp(this.form.email, this.form.password, {
        cedula: this.form.cedula,
        username: this.form.username,
        first_name: this.form.firstName,
        last_name: this.form.lastName,
        silais: this.form.silais,
        tipo_sangre: this.form.tipoSangre,
        genero: this.form.genero,
        municipio: this.form.municipio,
        telefono: this.form.telefono,
        fecha_nac: this.form.fechaNac,
        peso: this.form.peso,
        altura: this.form.altura,
        direccion: this.form.direccion
      })
      .subscribe(({ error }) => {
        this.loading = false;
        if (error) {
          this.error = error.message;
          return;
        }
        this.router.navigateByUrl('/login');
      });
  }
}
