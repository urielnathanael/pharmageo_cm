// ============================================================================
// PharmaGeo CM — kpi-card.component.ts
// Composant enfant : affiche une carte KPI
// ============================================================================

import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

interface KpiMetric {
  icon: string;
  value: number | string;
  label: string;
  color: 'cyan' | 'green' | 'red' | 'amber' | 'blue';
  suffix?: string;
  link?: string;
}

@Component({
  selector: 'app-kpi-card',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div class="kpi-card" [ngClass]="'kpi-' + metric.color">
      <div class="kpi-header">
        <span class="kpi-icon">{{ metric.icon }}</span>
      </div>

      <div class="kpi-body">
        <div class="kpi-value">
          {{ metric.value }}<span *ngIf="metric.suffix" class="suffix">{{ metric.suffix }}</span>
        </div>
        <p class="kpi-label">{{ metric.label }}</p>
      </div>
    </div>
  `,
  styles: [`
    :host {
      display: block;
    }

    .kpi-card {
      display: flex;
      flex-direction: column;
      gap: 16px;
      padding: 24px;
      background: linear-gradient(135deg, #1a1a1a 0%, #222 100%);
      border: 1px solid #333;
      border-radius: 12px;
      cursor: pointer;
      transition: all 0.3s ease;
      position: relative;
      overflow: hidden;

      &::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 2px;
        background: var(--kpi-color);
        opacity: 0.5;
      }

      &:hover {
        border-color: var(--kpi-color);
        box-shadow: 0 8px 24px rgba(0, 217, 163, 0.15);
        transform: translateY(-4px);

        .kpi-value {
          color: var(--kpi-color);
        }
      }

      .kpi-header {
        display: flex;
        align-items: center;
        justify-content: space-between;

        .kpi-icon {
          font-size: 32px;
          line-height: 1;
        }
      }

      .kpi-body {
        display: flex;
        flex-direction: column;
        gap: 8px;

        .kpi-value {
          font-size: 48px;
          font-weight: 700;
          color: var(--kpi-color);
          line-height: 1;
          transition: color 0.3s ease;

          .suffix {
            font-size: 28px;
            margin-left: 4px;
          }
        }

        .kpi-label {
          font-size: 14px;
          color: #999;
          margin: 0;
          font-weight: 500;
        }
      }
    }

    /* Color variants */
    .kpi-cyan {
      --kpi-color: #00d9a3;
    }

    .kpi-green {
      --kpi-color: #22c55e;
    }

    .kpi-red {
      --kpi-color: #ef4444;
    }

    .kpi-amber {
      --kpi-color: #f59e0b;
    }

    .kpi-blue {
      --kpi-color: #3b82f6;
    }
  `]
})
export class KpiCardComponent {
  @Input({ required: true }) metric!: KpiMetric;
}
