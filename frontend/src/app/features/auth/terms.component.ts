// Nathanael Ketsiam — PharmaGeo CM — terms.component.ts
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-terms', standalone: true, imports: [RouterLink, FooterComponent],
  template: `
    <div class="page-wrap">
      <nav class="top-nav"><a routerLink="/">← Accueil</a></nav>
      <main class="content">
        <h1>Conditions Générales d'Utilisation</h1>
        <p class="updated">Dernière mise à jour : Avril 2026</p>
        <section>
          <h2>1. Présentation du service</h2>
          <p>PharmaGeo CM est une plateforme de géolocalisation de médicaments au Cameroun. Elle met en relation les patients avec les pharmacies disposant des médicaments recherchés.</p>
        </section>
        <section>
          <h2>2. Clause de non-responsabilité médicale</h2>
          <p><strong>PharmaGeo CM n'est pas un service médical.</strong> Les informations fournies sur les disponibilités de médicaments sont indicatives. Consultez toujours un professionnel de santé qualifié avant toute décision médicale.</p>
        </section>
        <section>
          <h2>3. Fiabilité des données de stock</h2>
          <p>Les données de stock sont saisies par les pharmaciens partenaires. PharmaGeo CM ne garantit pas leur exactitude en temps réel. Un médicament affiché disponible peut être en rupture à votre arrivée.</p>
        </section>
        <section>
          <h2>4. Utilisation acceptable</h2>
          <p>L'utilisation de la plateforme est réservée aux personnes physiques pour un usage personnel et non commercial. Toute tentative de manipulation des données ou d'accès non autorisé est strictement interdite.</p>
        </section>
        <section>
          <h2>5. Propriété intellectuelle</h2>
          <p>PharmaGeo CM et tous ses contenus sont la propriété exclusive de Nathanael Ketsiam. Toute reproduction sans autorisation est interdite.</p>
        </section>
        <section>
          <h2>6. Droit applicable</h2>
          <p>Les présentes CGU sont régies par le droit camerounais. En cas de litige, les tribunaux de Yaoundé sont seuls compétents.</p>
        </section>
      </main>
      <app-footer></app-footer>
    </div>
  `,
  styles: [`
    .page-wrap { min-height: 100vh; }
    .top-nav { background: #1e3a5f; padding: 1rem 1.5rem; a { color: #fff; text-decoration: none; font-size: 0.95rem; } }
    .content { max-width: 800px; margin: 0 auto; padding: 2rem 1.5rem; }
    h1 { font-size: 1.75rem; font-weight: 800; color: #111827; margin: 0 0 0.5rem; }
    .updated { color: #6b7280; font-size: 0.875rem; margin: 0 0 2rem; }
    section { margin-bottom: 2rem; }
    h2 { font-size: 1.1rem; font-weight: 700; color: #1e3a5f; margin: 0 0 0.75rem; }
    p { color: #374151; line-height: 1.7; margin: 0; font-size: 1rem; }
  `]
})
export class TermsComponent {}
