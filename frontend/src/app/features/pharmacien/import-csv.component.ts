// Nathanael Ketsiam — PharmaGeo CM — import-csv.component.ts
import { Component, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { NgIf, NgFor } from '@angular/common';
import { ApiService } from '../../core/services/api.service';
import { ToastService } from '../../core/services/toast.service';
import { HeaderComponent } from '../../layout/header/header.component';
import { FooterComponent } from '../../layout/footer/footer.component';

@Component({
  selector: 'app-import-csv', standalone: true,
  imports: [RouterLink, NgIf, NgFor, HeaderComponent, FooterComponent],
  template: `
    <app-header></app-header>
    <main class="page-container">
      <div class="page-header">
        <a routerLink="/pharmacien/stocks" class="back-link">← Mes stocks</a>
        <h1>📥 Importer des stocks via CSV</h1>
      </div>
      <div class="import-card">
        <div class="format-info">
          <h3>📋 Format requis</h3>
          <p>Le fichier CSV doit contenir les colonnes suivantes :</p>
          <code class="csv-example">nom_medicament;quantite;prix_fcfa</code>
          <p>Encodage : UTF-8. Séparateur : point-virgule (;)</p>
        </div>
        <div class="upload-zone" (click)="fileInput.click()" [class.dragging]="dragging"
             (dragover)="$event.preventDefault(); dragging = true" (dragleave)="dragging = false"
             (drop)="onDrop($event)">
          <div class="upload-icon">📂</div>
          <p>Cliquez ou glissez votre fichier CSV ici</p>
          <span class="upload-hint">Formats acceptés : .csv (max 5MB)</span>
          <input #fileInput type="file" accept=".csv" style="display:none" (change)="onFileSelect($event)" />
        </div>
        <div *ngIf="fileName()" class="file-selected">
          ✅ Fichier sélectionné : <strong>{{ fileName() }}</strong>
        </div>
        <div *ngIf="preview().length > 0" class="preview">
          <h4>Aperçu ({{ preview().length }} lignes)</h4>
          <table class="preview-table">
            <tr *ngFor="let row of preview().slice(0,5)"><td>{{ row }}</td></tr>
          </table>
        </div>
        <button class="btn-upload" [disabled]="!fileName() || uploading()" (click)="upload()">
          {{ uploading() ? 'Import en cours...' : '📤 Importer les stocks' }}
        </button>
      </div>
    </main>
    <app-footer></app-footer>
  `,
  styles: [`
    .page-container{max-width:700px;margin:0 auto;padding:1.5rem 1rem}
    .page-header{margin-bottom:1.5rem;h1{font-size:1.4rem;font-weight:700;margin:.5rem 0 0}}
    .back-link{color:#2563eb;text-decoration:none;font-size:.9rem}
    .import-card{background:#fff;border-radius:12px;padding:1.5rem;box-shadow:0 1px 4px rgba(0,0,0,.08)}
    .format-info{background:#f9fafb;border-radius:8px;padding:1rem;margin-bottom:1.5rem;h3{margin:0 0 .5rem;font-size:1rem}p{color:#6b7280;font-size:.9rem;margin:.25rem 0}}
    .csv-example{display:block;background:#1e3a5f;color:#60a5fa;padding:.75rem 1rem;border-radius:6px;font-size:.95rem;margin:.5rem 0}
    .upload-zone{border:2px dashed #d1d5db;border-radius:12px;padding:2.5rem;text-align:center;cursor:pointer;transition:all .15s;
      &:hover,.dragging{border-color:#2563eb;background:#eff6ff}
      p{color:#374151;font-size:1rem;margin:.5rem 0}}
    .upload-icon{font-size:3rem}
    .upload-hint{color:#9ca3af;font-size:.85rem}
    .file-selected{background:#dcfce7;color:#15803d;padding:.75rem 1rem;border-radius:8px;margin-top:1rem;font-size:.95rem}
    .preview{margin-top:1rem;h4{font-size:.9rem;font-weight:600;margin:0 0 .5rem}}
    .preview-table{width:100%;border-collapse:collapse;td{padding:.4rem .6rem;border:1px solid #e5e7eb;font-size:.85rem;font-family:monospace}}
    .btn-upload{width:100%;min-height:52px;background:#16a34a;color:#fff;border:none;border-radius:10px;font-size:1rem;font-weight:700;cursor:pointer;margin-top:1.5rem;&:disabled{opacity:.6}}
  `]
})
export class ImportCsvComponent {
  private api = inject(ApiService); private toast = inject(ToastService);
  fileName = signal(''); preview = signal<string[]>([]); uploading = signal(false); dragging = false;
  private file: File | null = null;

  onFileSelect(e: Event): void {
    const f = (e.target as HTMLInputElement).files?.[0];
    if (f) this.processFile(f);
  }

  onDrop(e: DragEvent): void {
    e.preventDefault(); this.dragging = false;
    const f = e.dataTransfer?.files?.[0];
    if (f) this.processFile(f);
  }

  private processFile(f: File): void {
    this.file = f; this.fileName.set(f.name);
    const reader = new FileReader();
    reader.onload = (e) => {
      const lines = (e.target?.result as string).split('\n').filter(Boolean);
      this.preview.set(lines);
    };
    reader.readAsText(f);
  }

  upload(): void {
    if (!this.file) return;
    this.uploading.set(true);
    const fd = new FormData(); fd.append('file', this.file);
    this.api.post('/pharmacien/stocks/import-csv', fd).subscribe({
      next: res => { if (res.success) this.toast.success('Stocks importés avec succès !'); else this.toast.error(res.message); this.uploading.set(false); },
      error: err => { this.toast.error(err.userMessage); this.uploading.set(false); }
    });
  }
}
