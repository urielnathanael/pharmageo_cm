// Nathanael Ketsiam — PharmaGeo CM — stats.component.ts
import { Component } from '@angular/core';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-stats', standalone: true, imports: [HeaderComponent, FooterComponent],
  template: `<app-header></app-header><main class="page-container"><h1>📈 Statistiques</h1><p class="text-muted">Les graphiques et statistiques avancées seront disponibles ici.</p></main><app-footer></app-footer>`,
  styles: [`.page-container{max-width:1200px;margin:0 auto;padding:1.5rem 1rem}h1{font-size:1.5rem;font-weight:700;margin:0 0 1rem}.text-muted{color:#6b7280}`]
})
export class StatsComponent {}
