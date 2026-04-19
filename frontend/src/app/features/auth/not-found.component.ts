// Nathanael Ketsiam — PharmaGeo CM — not-found.component.ts
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
@Component({ selector: 'app-not-found', standalone: true, imports: [RouterLink],
  template: `<div class="err"><div class="err-code">404</div><h1>Page introuvable</h1><p>La page que vous cherchez n'existe pas ou a été déplacée.</p><a routerLink="/" class="btn-home">🏠 Retour à l'accueil</a></div>`,
  styles: [`.err{min-height:100vh;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:2rem;gap:1rem}.err-code{font-size:6rem;font-weight:900;color:#e5e7eb}h1{font-size:1.5rem;color:#111827;margin:0}p{color:#6b7280;margin:0}.btn-home{background:#2563eb;color:#fff;text-decoration:none;padding:0.875rem 1.5rem;border-radius:10px;font-size:1rem;font-weight:600;min-height:48px;display:flex;align-items:center}&:hover{background:#1d4ed8}`]
})
export class NotFoundComponent {}
