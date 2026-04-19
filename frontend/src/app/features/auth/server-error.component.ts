// Nathanael Ketsiam — PharmaGeo CM — server-error.component.ts
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
@Component({ selector: 'app-server-error', standalone: true, imports: [RouterLink],
  template: `<div class="err"><div class="err-code">500</div><h1>Erreur serveur</h1><p>Une erreur inattendue s'est produite. Veuillez réessayer dans quelques instants.</p><a routerLink="/" class="btn-home">🏠 Retour à l'accueil</a></div>`,
  styles: [`.err{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:2rem;gap:1rem}.err-code{font-size:6rem;font-weight:900;color:#fecaca}h1{font-size:1.5rem;color:#111827;margin:0}p{color:#6b7280;margin:0;max-width:400px}.btn-home{background:#2563eb;color:#fff;text-decoration:none;padding:.875rem 1.5rem;border-radius:10px;font-size:1rem;font-weight:600;display:flex;align-items:center;min-height:48px}`]
})
export class ServerErrorComponent {}
