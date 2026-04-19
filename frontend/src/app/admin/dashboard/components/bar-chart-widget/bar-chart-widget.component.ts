// ============================================================================
// PharmaGeo CM — bar-chart-widget.component.ts
// Composant enfant : graphique barre (réservations 7j)
// ============================================================================

import { Component, Input, ViewChild, ElementRef, AfterViewInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Chart, ChartConfiguration, registerables } from 'chart.js';

Chart.register(...registerables);

interface BarChartData {
  labels: string[];
  values: number[];
}

interface WidgetState<T> {
  loading: boolean;
  error: string | null;
  data: T | null;
}

@Component({
  selector: 'app-bar-chart-widget',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="bar-chart-widget">
      <div class="widget-header">
        <div class="widget-title-section">
          <h3 class="widget-title">{{ title }}</h3>
          <p class="widget-subtitle">{{ subtitle }}</p>
        </div>
        <span class="flux-badge">📊 FLUX TRANSACTIONNEL</span>
      </div>

      <div class="widget-content">
        <!-- Loading -->
        <div *ngIf="loading" class="loading-state">
          <p>Chargement du graphique...</p>
        </div>

        <!-- Error -->
        <div *ngIf="error && !loading" class="error-state">
          <p>{{ error }}</p>
        </div>

        <!-- Chart -->
        <div *ngIf="!loading && !error && widget.data" class="chart-wrapper">
          <canvas #chartCanvas></canvas>
        </div>

        <!-- Empty -->
        <div *ngIf="!loading && !error && !widget.data" class="empty-state">
          <p>Aucune donnée disponible</p>
        </div>
      </div>
    </div>
  `,
  styles: [`
    :host {
      display: block;
      height: 100%;
    }

    .bar-chart-widget {
      display: flex;
      flex-direction: column;
      height: 100%;
      padding: 24px;
      gap: 20px;

      .widget-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        gap: 16px;

        .widget-title-section {
          flex: 1;

          .widget-title {
            font-size: 18px;
            font-weight: 600;
            color: #fff;
            margin: 0 0 4px 0;
          }

          .widget-subtitle {
            font-size: 14px;
            color: #999;
            margin: 0;
          }
        }

        .flux-badge {
          font-size: 11px;
          font-weight: 600;
          color: #00d9a3;
          white-space: nowrap;
          padding: 4px 8px;
          background: rgba(0, 217, 163, 0.1);
          border-radius: 4px;
          border: 1px solid rgba(0, 217, 163, 0.3);
        }
      }

      .widget-content {
        flex: 1;
        display: flex;
        align-items: center;
        justify-content: center;
        min-height: 300px;

        .loading-state,
        .error-state,
        .empty-state {
          text-align: center;
          color: #999;
          font-size: 14px;

          p {
            margin: 0;
          }
        }

        .error-state {
          color: #ef4444;
        }

        .chart-wrapper {
          width: 100%;
          height: 100%;
          display: flex;
          align-items: center;
          justify-content: center;

          canvas {
            max-height: 300px;
            max-width: 100%;
          }
        }
      }
    }
  `]
})
export class BarChartWidgetComponent implements AfterViewInit {
  @Input({ required: true }) title: string = 'Volume de réservations';
  @Input({ required: true }) subtitle: string = 'Analyse des 7 derniers jours';
  @Input({ required: true }) widget!: WidgetState<BarChartData>;
  @Input({ required: true }) loading: boolean = false;
  @Input({ required: true }) error: string | null = null;

  @ViewChild('chartCanvas') chartCanvas!: ElementRef<HTMLCanvasElement>;
  private chart: Chart | null = null;

  constructor(private cdr: ChangeDetectorRef) {}

  ngAfterViewInit(): void {
    if (this.widget.data && this.chartCanvas) {
      this.initChart();
    }
  }

  ngOnChanges(): void {
    if (this.widget.data && this.chartCanvas) {
      setTimeout(() => this.initChart(), 100);
    }
  }

  private initChart(): void {
    if (!this.chartCanvas?.nativeElement) return;

    if (this.chart) {
      this.chart.destroy();
    }

    const data = this.widget.data!;
    const ctx = this.chartCanvas.nativeElement.getContext('2d');
    if (!ctx) return;

    const gradient = ctx.createLinearGradient(0, 0, 0, 400);
    gradient.addColorStop(0, 'rgba(0, 217, 163, 0.5)');
    gradient.addColorStop(1, 'rgba(0, 217, 163, 0.05)');

    const config: ChartConfiguration<'bar'> = {
      type: 'bar',
      data: {
        labels: data.labels,
        datasets: [
          {
            label: 'Réservations',
            data: data.values,
            backgroundColor: data.values.map((_, idx) =>
              idx === data.values.length - 1 ? '#00d9a3' : '#1a7f5e'
            ),
            borderColor: 'transparent',
            borderRadius: 8,
            borderSkipped: false
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: {
              color: 'rgba(255, 255, 255, 0.05)'
            },
            border: {
              display: false
            },
            ticks: { color: '#999' }
          },
          x: {
            grid: { display: false },
            ticks: { color: '#999' }
          }
        }
      }
    };

    this.chart = new Chart(ctx, config);
    this.cdr.detectChanges();
  }
}
