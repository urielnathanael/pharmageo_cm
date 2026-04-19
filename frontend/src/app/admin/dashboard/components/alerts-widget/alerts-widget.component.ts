// ============================================================================
// PharmaGeo CM — alerts-widget.component.ts
// Composant enfant : alertes critiques
// ============================================================================

import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterLink } from '@angular/router';

interface CriticalAlert {
  id: string;
  type: 'sync' | 'security' | 'database';
  title: string;
  description: string;
  timestamp: string;
  severity: 'critical';
}

interface WidgetState<T> {
  loading: boolean;
  error: string | null;
  data: T | null;
}

@Component({
  selector: 'app-alerts-widget',
  standalone: true,
  imports: [CommonModule, RouterLink],
  template: `
    <div class="alerts-widget">
      <div class="widget-header">
        <h3 class="widget-title">Dernières alertes critiques</h3>
        <a routerLink="/admin/alerts" class="view-all-link">Voir tout l'historique</a>
      </div>

      <div class="widget-content">
        <!-- Loading -->
        <div *ngIf="loading" class="loading-state">
          <div class="skeleton-alert" *ngFor="let i of [0, 1, 2]"></div>
        </div>

        <!-- Error -->
        <div *ngIf="error && !loading" class="error-state">
          <p>{{ error }}</p>
        </div>

        <!-- Alerts -->
        <div *ngIf="!loading && !error && widget.data && widget.data.length > 0" class="alerts-list">
          <div class="alert-item" *ngFor="let alert of widget.data">
            <div class="alert-icon">{{ getIconForType(alert.type) }}</div>

            <div class="alert-content">
              <div class="alert-title">
                {{ alert.title }}
              </div>
              <p class="alert-description">
                {{ alert.description }}
              </p>
            </div>

            <div class="alert-meta">
              <span class="alert-badge">CRITIQUE</span>
              <span class="alert-time">{{ getRelativeTime(alert.timestamp) }}</span>
            </div>
          </div>
        </div>

        <!-- Empty -->
        <div *ngIf="!loading && !error && (!widget.data || widget.data.length === 0)" class="empty-state">
          <p>✓ Aucune alerte critique</p>
        </div>
      </div>
    </div>
  `,
  styles: [`
    :host {
      display: block;
      height: 100%;
    }

    .alerts-widget {
      display: flex;
      flex-direction: column;
      height: 100%;
      gap: 20px;

      .widget-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: 0 24px 16px 24px;
        border-bottom: 1px solid #333;

        .widget-title {
          font-size: 16px;
          font-weight: 600;
          color: #fff;
          margin: 0;
        }

        .view-all-link {
          font-size: 13px;
          color: #00d9a3;
          text-decoration: none;
          font-weight: 500;
          transition: color 0.3s ease;

          &:hover {
            color: #00b388;
            text-decoration: underline;
          }
        }
      }

      .widget-content {
        flex: 1;
        overflow-y: auto;
        padding: 0;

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
          padding: 24px;
          display: flex;
          flex-direction: column;
          gap: 12px;

          .skeleton-alert {
            height: 80px;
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
          padding: 24px;
          text-align: center;
          color: #ef4444;
          font-size: 14px;

          p {
            margin: 0;
          }
        }

        .empty-state {
          padding: 24px;
          text-align: center;
          color: #00d9a3;
          font-size: 14px;

          p {
            margin: 0;
          }
        }

        .alerts-list {
          display: flex;
          flex-direction: column;
          gap: 16px;
          padding: 24px;

          .alert-item {
            display: flex;
            gap: 16px;
            padding: 16px;
            background: rgba(0, 217, 163, 0.05);
            border-left: 4px solid #ef4444;
            border-radius: 8px;
            transition: all 0.3s ease;

            &:hover {
              background: rgba(0, 217, 163, 0.1);
              border-left-color: #00d9a3;
            }

            .alert-icon {
              font-size: 24px;
              line-height: 1;
              flex-shrink: 0;
            }

            .alert-content {
              flex: 1;

              .alert-title {
                font-size: 14px;
                font-weight: 600;
                color: #fff;
                margin-bottom: 4px;
              }

              .alert-description {
                font-size: 12px;
                color: #999;
                margin: 0;
                line-height: 1.4;
              }
            }

            .alert-meta {
              display: flex;
              flex-direction: column;
              align-items: flex-end;
              gap: 8px;
              flex-shrink: 0;

              .alert-badge {
                font-size: 11px;
                font-weight: 600;
                color: #fff;
                background: #ef4444;
                padding: 4px 8px;
                border-radius: 4px;
              }

              .alert-time {
                font-size: 12px;
                color: #999;
                white-space: nowrap;
              }
            }
          }
        }
      }
    }
  `]
})
export class AlertsWidgetComponent {
  @Input({ required: true }) widget!: WidgetState<CriticalAlert[]>;
  @Input({ required: true }) loading: boolean = false;
  @Input({ required: true }) error: string | null = null;

  getIconForType(type: string): string {
    const icons: Record<string, string> = {
      sync: '🔄',
      security: '🔒',
      database: '📊'
    };
    return icons[type] || '⚠️';
  }

  getRelativeTime(timestamp: string): string {
    try {
      const date = new Date(timestamp);
      const now = new Date();
      const seconds = Math.floor((now.getTime() - date.getTime()) / 1000);

      if (seconds < 60) return 'À l\'instant';
      if (seconds < 3600) return `Il y a ${Math.floor(seconds / 60)}m`;
      if (seconds < 86400) return `Il y a ${Math.floor(seconds / 3600)}h`;
      return `Il y a ${Math.floor(seconds / 86400)}j`;
    } catch {
      return timestamp;
    }
  }
}
