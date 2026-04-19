// Nathanael Ketsiam — PharmaGeo CM — print.service.ts
import { Injectable } from '@angular/core';
import { User, ConnectionLog } from '../models/user.model';

declare const jspdf: any;

@Injectable({ providedIn: 'root' })
export class PrintService {

  private async getJsPDF() {
    // Lazy load jsPDF
    const { jsPDF } = await import('jspdf');
    const autoTable = (await import('jspdf-autotable')).default;
    return { jsPDF, autoTable };
  }

  private addHeader(doc: any, title: string, adminName: string): void {
    doc.setFillColor(30, 58, 95);
    doc.rect(0, 0, 210, 20, 'F');
    doc.setTextColor(255, 255, 255);
    doc.setFontSize(14);
    doc.setFont('helvetica', 'bold');
    doc.text('💊 PharmaGeo CM', 10, 13);
    doc.setFontSize(10);
    doc.setFont('helvetica', 'normal');
    doc.text(title, 80, 13);
    doc.setTextColor(0, 0, 0);
    doc.setFontSize(9);
    doc.text(
      `Généré le ${new Date().toLocaleDateString('fr-FR')} à ${new Date().toLocaleTimeString('fr-FR')} par ${adminName}`,
      10, 27
    );
  }

  private addFooter(doc: any, pageCount: number): void {
    for (let i = 1; i <= pageCount; i++) {
      doc.setPage(i);
      doc.setFontSize(8);
      doc.setTextColor(150, 150, 150);
      doc.text('PharmaGeo CM — Confidentiel', 10, 292);
      doc.text(`Page ${i}/${pageCount}`, 180, 292);
      // Watermark
      doc.setTextColor(220, 220, 220);
      doc.setFontSize(50);
      doc.setFont('helvetica', 'bold');
      doc.saveGraphicsState?.();
      doc.text('CONFIDENTIEL', 30, 180, { angle: 45 });
      doc.setTextColor(0, 0, 0);
    }
  }

  async printUsersList(users: User[], adminName: string): Promise<void> {
    const { jsPDF } = await this.getJsPDF();
    const doc = new jsPDF({ orientation: 'landscape' });
    this.addHeader(doc, 'Liste des Utilisateurs', adminName);

    const rows = users.map(u => [
      `${u.first_name} ${u.last_name}`,
      u.email,
      u.phone ?? '—',
      u.role.toUpperCase(),
      u.is_blacklisted ? 'Liste noire' : u.is_active ? 'Actif' : 'Désactivé',
      u.last_login_at ? new Date(u.last_login_at).toLocaleDateString('fr-FR') : '—',
      new Date(u.created_at).toLocaleDateString('fr-FR')
    ]);

    (doc as any).autoTable({
      head: [['Nom Prénom', 'Email', 'Téléphone', 'Rôle', 'Statut', 'Dernière connexion', 'Inscription']],
      body: rows,
      startY: 32,
      styles: { fontSize: 8, cellPadding: 3 },
      headStyles: { fillColor: [30, 58, 95] }
    });

    this.addFooter(doc, doc.getNumberOfPages());
    doc.save(`pharmageo-utilisateurs-${Date.now()}.pdf`);
  }

  async printUserDetail(user: User, logs: ConnectionLog[], adminName: string): Promise<void> {
    const { jsPDF } = await this.getJsPDF();
    const doc = new jsPDF();
    this.addHeader(doc, 'Fiche Utilisateur', adminName);

    doc.setFontSize(12);
    doc.setFont('helvetica', 'bold');
    doc.text(`${user.first_name} ${user.last_name}`, 10, 35);
    doc.setFont('helvetica', 'normal');
    doc.setFontSize(10);
    const infos = [
      ['Email', user.email],
      ['Téléphone', user.phone ?? '—'],
      ['Rôle', user.role.toUpperCase()],
      ['Statut', user.is_blacklisted ? 'Liste noire' : user.is_active ? 'Actif' : 'Désactivé'],
      ['Inscription', new Date(user.created_at).toLocaleDateString('fr-FR')],
      ['Dernière connexion', user.last_login_at ? new Date(user.last_login_at).toLocaleDateString('fr-FR') : '—'],
      ['Nombre de connexions', String(user.login_count)]
    ];
    infos.forEach(([label, val], i) => {
      doc.setFont('helvetica', 'bold');
      doc.text(`${label} :`, 10, 45 + i * 8);
      doc.setFont('helvetica', 'normal');
      doc.text(val, 60, 45 + i * 8);
    });

    // Historique connexions
    doc.setFont('helvetica', 'bold');
    doc.setFontSize(11);
    doc.text('Historique des connexions (10 dernières)', 10, 110);

    (doc as any).autoTable({
      head: [['Date/Heure', 'Événement', 'Adresse IP', 'Résultat']],
      body: logs.slice(0, 10).map(l => [
        new Date(l.created_at).toLocaleString('fr-FR'),
        l.event_type,
        l.ip_address,
        l.failure_reason ?? 'OK'
      ]),
      startY: 115,
      styles: { fontSize: 8 },
      headStyles: { fillColor: [30, 58, 95] }
    });

    this.addFooter(doc, doc.getNumberOfPages());
    doc.save(`pharmageo-fiche-${user.id}.pdf`);
  }

  async printConnectionLogs(logs: ConnectionLog[], adminName: string): Promise<void> {
    const { jsPDF } = await this.getJsPDF();
    const doc = new jsPDF({ orientation: 'landscape' });
    this.addHeader(doc, 'Journal des Connexions', adminName);

    (doc as any).autoTable({
      head: [['Date/Heure', 'Utilisateur ID', 'Événement', 'Adresse IP', 'Motif']],
      body: logs.map(l => [
        new Date(l.created_at).toLocaleString('fr-FR'),
        l.user_id,
        l.event_type,
        l.ip_address,
        l.failure_reason ?? '—'
      ]),
      startY: 32,
      styles: { fontSize: 8 },
      headStyles: { fillColor: [30, 58, 95] }
    });

    this.addFooter(doc, doc.getNumberOfPages());
    doc.save(`pharmageo-connexions-${Date.now()}.pdf`);
  }

  exportToCsv(data: Record<string, unknown>[], columns: string[], filename: string): void {
    const BOM = '\uFEFF';
    const header = columns.join(';');
    const rows = data.map(row =>
      columns.map(col => `"${String(row[col] ?? '').replace(/"/g, '""')}"`).join(';')
    );
    const csv = BOM + [header, ...rows].join('\n');
    const blob = new Blob([csv], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = `${filename}.csv`;
    a.click(); URL.revokeObjectURL(url);
  }
}
