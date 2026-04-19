// Nathanael Ketsiam — PharmaGeo CM — footer.component.ts
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';

@Component({
  selector: 'app-footer',
  standalone: true,
  imports: [RouterLink],
  templateUrl: './footer.component.html',
  styles: [`
    .footer { background: var(--pg-surface-low); border-top: 1px solid var(--pg-outline-variant); padding: 1.5rem 1rem; }
    .footer__inner { max-width: 1280px; margin: 0 auto; text-align: center; display: flex; flex-direction: column; gap: 0.75rem; }
    .footer__disclaimer { color: var(--pg-on-surface-muted); font-size: 0.875rem; margin: 0; }
    .footer__links { display: flex; gap: 1.5rem; justify-content: center; flex-wrap: wrap; }
    .footer__links a { color: var(--pg-secondary); text-decoration: none; font-size: 0.875rem; transition: opacity 0.15s; }
    .footer__links a:hover { text-decoration: underline; opacity: 0.8; }
    .footer__copy { color: var(--pg-outline); font-size: 0.75rem; margin: 0; }
`]
})
export class FooterComponent {
  year = new Date().getFullYear();
}
