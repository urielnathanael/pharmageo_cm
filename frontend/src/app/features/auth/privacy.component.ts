// Nathanael Ketsiam — PharmaGeo CM — privacy.component.ts
import { Component } from '@angular/core';
import { RouterLink } from '@angular/router';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-privacy', standalone: true, imports: [RouterLink, FooterComponent],
  template: `
    <div class="page-wrap">
      <nav class="top-nav"><a routerLink="/">← Accueil</a></nav>
      <main class="content">
        <h1>Politique de Confidentialité</h1>
        <p class="updated">Dernière mise à jour : Avril 2026</p>
        <section>
          <h2>Données collectées</h2>
          <p>PharmaGeo CM collecte : nom, prénom, adresse email, numéro de téléphone (optionnel), localisation GPS (avec votre consentement), historique de recherches de médicaments, et logs de connexion pour des raisons de sécurité.</p>
        </section>
        <section>
          <h2>Utilisation des données</h2>
          <p>Vos données sont utilisées uniquement pour fournir le service de localisation de médicaments, améliorer nos services, et assurer la sécurité de votre compte. Elles ne sont jamais vendues à des tiers.</p>
        </section>
        <section>
          <h2>Localisation GPS</h2>
          <p>La géolocalisation est demandée uniquement pour afficher les pharmacies proches de vous. Vous pouvez refuser et sélectionner votre ville manuellement. La position n'est pas stockée de manière permanente.</p>
        </section>
        <section>
          <h2>Vos droits</h2>
          <p>Conformément à la réglementation en vigueur, vous disposez d'un droit d'accès, de rectification et de suppression de vos données personnelles. Contactez-nous à privacy&#64;pharmageo.cm.</p>
        </section>
        <section>
          <h2>Conservation des données</h2>
          <p>Les logs de connexion sont conservés 90 jours. Les données de compte sont conservées pendant la durée de votre inscription et 30 jours après suppression du compte.</p>
        </section>
      </main>
      <app-footer></app-footer>
    </div>
  `,
  styles: [`.page-wrap{min-height:100vh}.top-nav{background:#1e3a5f;padding:1rem 1.5rem;a{color:#fff;text-decoration:none;font-size:.95rem}}.content{max-width:800px;margin:0 auto;padding:2rem 1.5rem}h1{font-size:1.75rem;font-weight:800;color:#111827;margin:0 0 .5rem}.updated{color:#6b7280;font-size:.875rem;margin:0 0 2rem}section{margin-bottom:2rem}h2{font-size:1.1rem;font-weight:700;color:#1e3a5f;margin:0 0 .75rem}p{color:#374151;line-height:1.7;margin:0;font-size:1rem}`]
})
export class PrivacyComponent {}
