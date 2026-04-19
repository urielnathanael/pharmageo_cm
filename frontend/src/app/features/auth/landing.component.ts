// Nathanael Ketsiam — PharmaGeo CM — landing.component.ts
import { Component, inject } from '@angular/core';
import { RouterLink, Router } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { NgIf } from '@angular/common';
import { AuthService } from '../../core/services/auth.service';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-landing',
  standalone: true,
  imports: [RouterLink, FormsModule, NgIf, FooterComponent],
  template: `
    <div class="landing">
      <!-- Nav -->
      <nav class="nav">
        <span class="nav-logo">💊 PharmaGeo CM</span>
        <div class="nav-links">
          <a *ngIf="!isLoggedIn" routerLink="/login" class="btn-nav">Connexion</a>
          <a *ngIf="!isLoggedIn" routerLink="/register" class="btn-nav btn-nav--primary">S'inscrire</a>
          <a *ngIf="isLoggedIn" [routerLink]="dashboardLink" class="btn-nav btn-nav--primary">Mon espace</a>
        </div>
      </nav>

      <!-- Hero -->
      <section class="hero">
        <div class="hero__content">
          <h1 class="hero__title">Trouvez vos médicaments<br>dans les pharmacies proches</h1>
          <p class="hero__sub">PharmaGeo CM vous géolocalise et affiche les stocks en temps réel dans les pharmacies du Cameroun.</p>

          <div class="hero__search">
            <input class="hero__input" type="text" placeholder="💊 Paracétamol, Amoxicilline..."
                   [(ngModel)]="query" (keyup.enter)="goSearch()" />
            <button class="hero__btn" (click)="goSearch()">Rechercher</button>
          </div>
          <p class="hero__disclaimer">⚕️ Outil de localisation uniquement — pas de consultation médicale</p>
        </div>
      </section>

      <!-- Features -->
      <section class="features">
        <div class="features__grid">
          <div class="feature-card">
            <div class="feature-icon">📍</div>
            <h3>Géolocalisé</h3>
            <p>Pharmacies classées par distance, avec temps estimé à pied et en moto-taxi.</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">💊</div>
            <h3>Stock en temps réel</h3>
            <p>Les pharmaciens mettent à jour leurs stocks directement sur la plateforme.</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">📱</div>
            <h3>Mobile-first</h3>
            <p>Conçu pour les téléphones africains, fonctionne même avec une connexion lente.</p>
          </div>
          <div class="feature-card">
            <div class="feature-icon">💬</div>
            <h3>Contact direct</h3>
            <p>Appelez ou envoyez un WhatsApp à la pharmacie en un clic.</p>
          </div>
        </div>
      </section>

      <!-- Pharmacy Partner CTA -->
      <section class="pharmacy-cta">
        <div class="pharmacy-cta__content">
          <h2>🏥 Vous êtes pharmacien ?</h2>
          <p>Rejoignez PharmaGeo CM et augmentez votre visibilité auprès de milliers de patients</p>
          <a routerLink="/pharmacy-register" class="btn-pharmacy">Devenir partenaire →</a>
        </div>
      </section>

      <app-footer></app-footer>
    </div>
  `,
  styles: [`
    .landing { min-height: 100vh; background: var(--pg-background); }
    .nav { background: rgba(13, 15, 18, 0.85); backdrop-filter: blur(20px); -webkit-backdrop-filter: blur(20px); border-bottom: 1px solid var(--pg-outline-variant); padding: 0 2rem; height: 64px; display: flex; align-items: center; justify-content: space-between; position: sticky; top: 0; z-index: 100; }
    .nav-logo { color: var(--pg-primary-container); font-size: 1.2rem; font-weight: 700; display: flex; align-items: center; gap: 0.5rem; }
    .nav-links { display: flex; gap: 0.5rem; }
    .btn-nav { color: var(--pg-on-surface-muted); text-decoration: none; padding: 0.6rem 1rem; border-radius: var(--pg-radius-md); font-size: 0.875rem; min-height: 44px; display: flex; align-items: center; transition: color 0.2s, background 0.2s; }
    .btn-nav:hover { color: var(--pg-on-surface); background: rgba(255,255,255,0.04); }
    .btn-nav--primary { background: linear-gradient(135deg, var(--pg-primary) 0%, var(--pg-primary-container) 100%); color: var(--pg-on-primary-container); font-weight: 600; border-radius: 9999px; }
    .btn-nav--primary:hover { opacity: 0.9; background: linear-gradient(135deg, var(--pg-primary) 0%, var(--pg-primary-container) 100%); color: var(--pg-on-primary-container); }
    .hero { background: var(--pg-surface-low); border-bottom: 1px solid var(--pg-outline-variant); color: var(--pg-on-surface); padding: 5rem 1.5rem; text-align: center; }
    .hero__content { max-width: 680px; margin: 0 auto; }
    .hero__title { font-size: clamp(1.75rem, 4vw, 2.75rem); font-weight: 800; line-height: 1.2; margin: 0 0 1rem; letter-spacing: -0.02em; background: linear-gradient(135deg, #fff 0%, var(--pg-on-surface-muted) 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; background-clip: text; }
    .hero__sub { font-size: 1.05rem; color: var(--pg-on-surface-muted); margin: 0 0 2rem; line-height: 1.6; }
    .hero__search { display: flex; gap: 0.5rem; max-width: 500px; margin: 0 auto 1rem; }
    @media (max-width: 480px) { .hero__search { flex-direction: column; } }
    .hero__input { flex: 1; height: 56px; padding: 0 1rem; background: var(--pg-surface-container); border: none; border-radius: var(--pg-radius-md); color: var(--pg-on-surface); font-size: 1rem; outline: none; font-family: 'Inter', sans-serif; }
    .hero__input::placeholder { color: var(--pg-on-surface-muted); }
    .hero__input:focus { box-shadow: 0 0 0 2px rgba(66, 229, 176, 0.2); }
    .hero__btn { min-height: 56px; padding: 0 1.5rem; background: linear-gradient(135deg, var(--pg-primary) 0%, var(--pg-primary-container) 100%); color: var(--pg-on-primary-container); border: none; border-radius: var(--pg-radius-full); font-size: 0.9375rem; font-weight: 700; font-family: 'Inter', sans-serif; cursor: pointer; transition: opacity 0.2s; }
    .hero__btn:hover { opacity: 0.9; }
    @media (max-width: 480px) { .hero__btn { width: 100%; } }
    .hero__disclaimer { font-size: 0.8rem; color: var(--pg-on-surface-muted); margin: 0; }
    .features { padding: 3rem 1.5rem; background: var(--pg-background); }
    .features__grid { max-width: 1024px; margin: 0 auto; display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 1.5rem; }
    .feature-card { background: var(--pg-surface-low); border: 1px solid var(--pg-outline-variant); border-radius: var(--pg-radius-lg); padding: 1.5rem; text-align: center; transition: background 0.2s; }
    .feature-card:hover { background: var(--pg-surface-container); }
    .feature-card h3 { font-size: 1rem; font-weight: 600; color: var(--pg-on-surface); margin: 0.75rem 0 0.5rem; }
    .feature-card p { color: var(--pg-on-surface-muted); font-size: 0.875rem; margin: 0; line-height: 1.6; }
    .feature-icon { font-size: 2rem; }
    .pharmacy-cta { background: rgba(66, 229, 176, 0.06); border-top: 1px solid rgba(66, 229, 176, 0.15); border-bottom: 1px solid rgba(66, 229, 176, 0.15); color: var(--pg-on-surface); padding: 3rem 1.5rem; text-align: center; }
    .pharmacy-cta__content { max-width: 600px; margin: 0 auto; }
    .pharmacy-cta h2 { font-size: 1.5rem; font-weight: 700; margin: 0 0 1rem; color: var(--pg-on-surface); }
    .pharmacy-cta p { font-size: 1rem; color: var(--pg-on-surface-muted); margin: 0 0 1.5rem; }
    .btn-pharmacy { display: inline-flex; align-items: center; gap: 0.5rem; background: linear-gradient(135deg, var(--pg-primary) 0%, var(--pg-primary-container) 100%); color: var(--pg-on-primary-container); padding: 0.875rem 2rem; border-radius: var(--pg-radius-full); text-decoration: none; font-weight: 700; font-size: 0.9375rem; min-height: 48px; transition: opacity 0.2s, transform 0.2s; }
    .btn-pharmacy:hover { opacity: 0.9; transform: translateY(-1px); }
`]
})
export class LandingComponent {
  private auth = inject(AuthService);
  private router = inject(Router);
  query = '';
  get isLoggedIn() { return this.auth.isLoggedIn(); }
  get dashboardLink() {
    const r = this.auth.currentUser()?.role;
    if (r === 'admin' || r === 'super_admin') return '/admin/dashboard';
    if (r === 'pharmacien') return '/pharmacien/dashboard';
    return '/dashboard';
  }
  goSearch(): void {
    if (this.isLoggedIn) {
      this.router.navigate(['/search'], { queryParams: { q: this.query } });
    } else {
      this.router.navigate(['/login']);
    }
  }
}
