// ============================================================================
// PharmaGeo CM — server-health-widget.component.ts
// Composant enfant : santé serveurs (CPU, RAM, Disk, Uptime)
// ============================================================================

import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

interface ServerHealth {
  cpu_usage: number;
  ram_usage: number;
  disk_usage: number;
  uptime_percentage: number;
}

interface WidgetState<T> {
  loading: boolean;
  error: string | null;
  data: T | null;
}

interface HealthMetric {
  label: string;
  value: number;
  unit: string;
  color: string;
}

@Component({
  selector: 'app-server-health-widget',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="server-health-widget">
      <div class="widget-header">
        <h3 class="widget-title">Santé des serveurs</h3>
      </div>

      <div class="widget-content">
        <!-- Loading -->
        <div *ngIf="loading" class="loading-state">
          <div class="skeleton-gauge" *ngFor="let i of [0, 1]"></div>
        </div>

        <!-- Error -->
        <div *ngIf="error && !loading" class="error-state">
          <p>{{ error }}</p>
        </div>

        <!-- Metrics -->
        <div *ngIf="!loading && !error && widget.data" class="metrics-grid">
          <div class="metric-gauge">
            <svg class="gauge-svg" viewBox="0 0 120 120">
              <!-- Background circle -->
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="#333"
                stroke-width="8"
              ></circle>

              <!-- Progress circle for CPU -->
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                [attr.stroke]="getCpuColor(widget.data.cpu_usage)"
                stroke-width="8"
                stroke-dasharray="314"
                [attr.stroke-dashoffset]="314 - (widget.data.cpu_usage / 100) * 314"
                transform="rotate(-90 60 60)"
                style="transition: stroke-dashoffset 0.5s ease"
              ></circle>
            </svg>
            <div class="gauge-label">
              <span class="gauge-value">{{ widget.data.cpu_usage }}%</span>
              <span class="gauge-name">CPU</span>
            </div>
            <p class="gauge-title">CHARGE SYSTÈME</p>
          </div>

          <div class="metric-gauge">
            <svg class="gauge-svg" viewBox="0 0 120 120">
              <!-- Background circle -->
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                stroke="#333"
                stroke-width="8"
              ></circle>

              <!-- Progress circle for RAM -->
              <circle
                cx="60"
                cy="60"
                r="50"
                fill="none"
                [attr.stroke]="getRamColor(widget.data.ram_usage)"
                stroke-width="8"
                stroke-dasharray="314"
                [attr.stroke-dashoffset]="314 - (widget.data.ram_usage / 100) * 314"
                transform="rotate(-90 60 60)"
                style="transition: stroke-dashoffset 0.5s ease"
              ></circle>
            </svg>
            <div class="gauge-label">
              <span class="gauge-value">{{ widget.data.ram_usage }}%</span>
              <span class="gauge-name">RAM</span>
            </div>
            <p class="gauge-title">MÉMOIRE VIVE</p>
          </div>
        </div>

        <!-- Additional metrics -->
        <div *ngIf="!loading && !error && widget.data" class="additional-metrics">
          <div class="metric-row">
            <span class="metric-label">Disque</span>
            <div class="metric-bar">
              <div
                class="metric-fill"
                [style.width.%]="widget.data.disk_usage"
                [ngClass]="getDiskClass(widget.data.disk_usage)"
              ></div>
            </div>
            <span class="metric-value">{{ widget.data.disk_usage }}%</span>
          </div>

          <div class="metric-row">
            <span class="metric-label">Disponibilité</span>
            <div class="metric-bar">
              <div
                class="metric-fill uptime"
                [style.width.%]="widget.data.uptime_percentage"
              ></div>
            </div>
            <span class="metric-value">{{ widget.data.uptime_percentage }}%</span>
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

    .server-health-widget {
      display: flex;
      flex-direction: column;
      height: 100%;
      gap: 20px;

      .widget-header {
        padding: 0 24px 16px 24px;
        border-bottom: 1px solid #333;

        .widget-title {
          font-size: 16px;
          font-weight: 600;
          color: #fff;
          margin: 0;
        }
      }

      .widget-content {
        flex: 1;
        display: flex;
        flex-direction: column;
        gap: 24px;
        padding: 24px;
        overflow-y: auto;

        &::-webkit-scrollbar {
          width: 6px;
        }

        &::-webkit-scrollbar-track {
          background: transparent;
        }

        &::-webkit-scrollbar-thumb {
          background: #444;
          border-radius: 3px;

          &:hover {
            background: #555;
          }
        }

        .loading-state {
          display: flex;
          gap: 24px;

          .skeleton-gauge {
            flex: 1;
            height: 150px;
            background: linear-gradient(
              90deg,
              #222 25%,
              #2a2a2a 50%,
              #222 75%
            );
            background-size: 200% 100%;
            animation: skeleton-loading 1.5s infinite;
            border-radius: 8px;
          }

          @keyframes skeleton-loading {
            0% {
              background-position: 200% 0;
            }
            100% {
              background-position: -200% 0;
            }
          }
        }

        .error-state {
          text-align: center;
          color: #ef4444;
          font-size: 14px;

          p {
            margin: 0;
          }
        }

        .empty-state {
          text-align: center;
          color: #999;
          font-size: 14px;

          p {
            margin: 0;
          }
        }

        .metrics-grid {
          display: grid;
          grid-template-columns: repeat(2, 1fr);
          gap: 24px;

          @media (max-width: 600px) {
            grid-template-columns: 1fr;
          }

          .metric-gauge {
            display: flex;
            flex-direction: column;
            align-items: center;
            gap: 12px;

            .gauge-svg {
              width: 120px;
              height: 120px;
              filter: drop-shadow(0 2px 4px rgba(0, 0, 0, 0.2));
            }

            .gauge-label {
              display: flex;
              flex-direction: column;
              align-items: center;
              gap: 4px;

              .gauge-value {
                font-size: 20px;
                font-weight: 700;
                color: #00d9a3;
              }

              .gauge-name {
                font-size: 12px;
                color: #999;
                font-weight: 600;
              }
            }

            .gauge-title {
              font-size: 11px;
              font-weight: 600;
              color: #666;
              text-transform: uppercase;
              letter-spacing: 0.5px;
              margin: 0;
            }
          }
        }

        .additional-metrics {
          display: flex;
          flex-direction: column;
          gap: 16px;

          .metric-row {
            display: flex;
            align-items: center;
            gap: 12px;

            .metric-label {
              min-width: 80px;
              font-size: 13px;
              color: #999;
              font-weight: 500;
            }

            .metric-bar {
              flex: 1;
              height: 8px;
              background: #333;
              border-radius: 4px;
              overflow: hidden;

              .metric-fill {
                height: 100%;
                background: linear-gradient(90deg, #ef4444, #f59e0b);
                border-radius: 4px;
                transition: width 0.5s ease;

                &.uptime {
                  background: linear-gradient(90deg, #22c55e, #00d9a3);
                }
              }
            }

            .metric-value {
              min-width: 40px;
              text-align: right;
              font-size: 13px;
              color: #00d9a3;
              font-weight: 600;
            }
          }
        }
      }
    }
  `]
})
export class ServerHealthWidgetComponent {
  @Input({ required: true }) widget!: WidgetState<ServerHealth>;
  @Input({ required: true }) loading: boolean = false;
  @Input({ required: true }) error: string | null = null;

  getCpuColor(usage: number): string {
    if (usage < 50) return '#00d9a3'; // Green
    if (usage < 80) return '#f59e0b'; // Amber
    return '#ef4444'; // Red
  }

  getRamColor(usage: number): string {
    if (usage < 50) return '#00d9a3'; // Green
    if (usage < 80) return '#f59e0b'; // Amber
    return '#ef4444'; // Red
  }

  getDiskClass(usage: number): string {
    if (usage < 50) return 'healthy';
    if (usage < 80) return 'warning';
    return 'critical';
  }
}
