import { Routes } from '@angular/router';
import { HomePageComponent } from './pages/home/home.page';
import { CampanasPageComponent } from './pages/campanas/campanas.page';
import { FeriasPageComponent } from './pages/ferias/ferias.page';
import { GaleriaPageComponent } from './pages/galeria/galeria.page';
import { MapaPageComponent } from './pages/mapa/mapa.page';
import { ContactoPageComponent } from './pages/contacto/contacto.page';
import { ChatPageComponent } from './pages/chat/chat.page';
import { PanelPageComponent } from './pages/panel/panel.page';
import { PerfilPageComponent } from './pages/perfil/perfil.page';
import { LoginPageComponent } from './pages/login/login.page';
import { RegisterPageComponent } from './pages/register/register.page';

export const routes: Routes = [
	{ path: '', component: HomePageComponent },
	{ path: 'campanas', component: CampanasPageComponent },
	{ path: 'ferias', component: FeriasPageComponent },
	{ path: 'galeria', component: GaleriaPageComponent },
	{ path: 'mapa', component: MapaPageComponent },
	{ path: 'contacto', component: ContactoPageComponent },
	{ path: 'chat', component: ChatPageComponent },
	{ path: 'panel', component: PanelPageComponent },
	{ path: 'perfil', component: PerfilPageComponent },
	{ path: 'login', component: LoginPageComponent },
	{ path: 'register', component: RegisterPageComponent },
	{ path: '**', redirectTo: '' }
];
