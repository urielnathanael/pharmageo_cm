// Nathanael Ketsiam — PharmaGeo CM — app.component.ts
import { Component } from '@angular/core';
import { RouterOutlet } from '@angular/router';
import { ConnectivityBannerComponent } from './shared/components/connectivity-banner/connectivity-banner.component';
import { ToastComponent } from './shared/components/toast/toast.component';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterOutlet, ConnectivityBannerComponent, ToastComponent],
  template: `
    <app-connectivity-banner></app-connectivity-banner>
    <app-toast></app-toast>
    <router-outlet></router-outlet>
  `
})
export class AppComponent {}
