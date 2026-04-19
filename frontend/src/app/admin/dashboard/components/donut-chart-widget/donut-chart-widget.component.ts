// ============================================================================
// PharmaGeo CM — donut-chart-widget.component.ts
// Composant enfant : graphique donut (répartition réseau)
// ============================================================================

import { Component, Input, ViewChild, ElementRef, AfterViewInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Chart, ChartConfiguration, registerables } from 'chart.js';

Chart.register(...registerables);

interface DonutChartItem {
  label: string;
  value: number;
  percentage: number;
}

interface WidgetState<T> {
  loading: boolean;
  error: string | null;
  data: T | null;
}

@Component({
  selector: 'app-donut-chart-widget',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="donut-chart-widget">
      <div class="widget-header">
        <div class="widget-title-section">
          <h3 class="widget-title">{{ title }}</h3>
          <p class="widget-subtitle">{{ subtitle }}</p>
        </div>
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

        <!-- Chart + Legend -->
        <div *ngIf="!loading && !error && widget.data" class="chart-container">
          <div class="chart-wrapper">
            <canvas #chartCanvas></canvas>
          </div>

          <div class="legend">
            <div class="legend-item" *ngFor="let item of widget.data">
              <span class="legend-dot" [style.background-color]="getColorForItem(item)"></span>
              <span class="legend-text">{{ item.label }}</span>
              <span class="legend-percentage">{{ item.percentage }}%</span>
            </div>
          </div>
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

    .donut-chart-widget {
      display: flex;
      flex-direction: column;
      height: 100%;
      padding: 24px;
      gap: 20px;

      .widget-header {
        .widget-title-section {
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

        .chart-container {
          display: flex;
          align-items: center;
          justify-content: space-between;
          gap: 24px;
          width: 100%;

          .chart-wrapper {
            flex: 0 0 auto;
            width: 250px;
            height: 250px;
            display: flex;
            align-items: center;
            justify-content: center;

            canvas {
              max-width: 100%;
              max-height: 100%;
            }
          }

          .legend {
            flex: 1;
            display: flex;
            flex-direction: column;
            gap: 12px;

            .legend-item {
              display: flex;
              align-items: center;
              gap: 12px;
              font-size: 13px;

              .legend-dot {
                width: 12px;
                height: 12px;
                border-radius: 50%;
                flex-shrink: 0;
              }

              .legend-text {
                color: #fff;
                flex: 1;
              }

              .legend-percentage {
                color: #00d9a3;
                font-weight: 600;
                min-width: 40px;
                text-align: right;
              }
            }
          }
        }
      }
    }

    @media (max-width: 768px) {
      .donut-chart-widget .widget-content .chart-container {
        flex-direction: column;
        gap: 16px;

        .chart-wrapper {
          width: 200px;
          height: 200px;
        }

        .legend {
          width: 100%;
        }
      }
    }
  `]
})
export class DonutChartWidgetComponent implements AfterViewInit {
  @Input({ required: true }) title: string = 'Répartition du réseau';
  @Input({ required: true }) subtitle: string = 'Par type d\'intégration';
  @Input({ required: true }) widget!: WidgetState<DonutChartItem[]>;
  @Input({ required: true }) loading: boolean = false;
  @Input({ required: true }) error: string | null = null;

  @ViewChild('chartCanvas') chartCanvas!: ElementRef<HTMLCanvasElement>;
  private chart: Chart | null = null;

  private colors = [
    '#3b82f6',  // blue
    '#00d9a3',  // cyan
    '#6b7280'   // gray
  ];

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
    const ctx: CanvasRenderingContext2D | null = this.chartCanvas.nativeElement.getContext('2d');
    if (!ctx) return;

    const config: ChartConfiguration<'doughnut'> = {
      type: 'doughnut',
      data: {
        labels: data.map(item => item.label),
        datasets: [
          {
            data: data.map(item => item.value),
            backgroundColor: this.colors,
            borderColor: '#1a1a1a',
            borderWidth: 2
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx: any) => {
                const item = data[ctx.dataIndex];
                return `${item.label}: ${item.percentage}%`;
              }
            }
          }
        }
      }
    };

    this.chart = new Chart(ctx, config);
    this.cdr.detectChanges();
  }

  getColorForItem(item: DonutChartItem): string {
    const index = this.widget.data?.indexOf(item) ?? 0;
    return this.colors[index % this.colors.length];
  }
}
