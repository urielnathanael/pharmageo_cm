// ============================================================
// PharmaGeo CM — Configuration Capacitor
// Fichier    : capacitor.config.ts
// Auteur     : Nathanael Ketsiam
// Version    : 1.0 | Avril 2026
// ============================================================
import type { CapacitorConfig } from '@capacitor/cli';

const config: CapacitorConfig = {
  appId:   'cm.pharmageo.app',
  appName: 'PharmaGeo CM',
  webDir:  'dist/pharmageo-cm/browser',
  server: {
    androidScheme: 'https',
    url:           'https://api.pharmageo.cm',
    cleartext:     false,
  },
  android: {
    allowMixedContent: false,
    minSdkVersion:     24,
    targetSdkVersion:  34,
  },
  plugins: {
    Geolocation: {
      permissions: ['ACCESS_FINE_LOCATION', 'ACCESS_COARSE_LOCATION'],
    },
    PushNotifications: {
      presentationOptions: ['badge', 'sound', 'alert'],
    },
    LocalNotifications: {
      smallIcon:  'ic_stat_icon_config_sample',
      iconColor:  '#006B35',
      sound:      'beep.wav',
    },
    Network: {},
    SplashScreen: {
      launchShowDuration:        2000,
      launchAutoHide:            true,
      backgroundColor:           '#006B35',
      androidSplashResourceName: 'splash',
      androidScaleType:          'CENTER_CROP',
      showSpinner:               false,
      splashFullScreen:          true,
      splashImmersive:           true,
    },
    StatusBar: {
      style:           'dark',
      backgroundColor: '#006B35',
      overlaysWebView: false,
    },
  },
};

export default config;
