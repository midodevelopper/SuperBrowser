import { Routes, Route } from 'react-router-dom';
import { MainLayout } from './components/layout/MainLayout';
import { ErrorBoundary } from './components/ErrorBoundary';
import Dashboard from './pages/Dashboard';
import { ProfilesPage } from './pages/ProfilesPage';
import { ProfileDetailPage } from './pages/ProfileDetailPage';
import { ProxiesPage } from './pages/ProxiesPage';
import { CookiesPage } from './pages/CookiesPage';
import { TagsPage } from './pages/TagsPage';
import { SettingsPage } from './pages/SettingsPage';
import { SyncPage } from './pages/SyncPage';
import { AntiDetectionPage } from './pages/AntiDetectionPage';
import { AdvancedFeaturesPage } from './pages/AdvancedFeaturesPage';
import { ExtensionsPage } from './pages/ExtensionsPage';
import { DNSResolversPage } from './pages/DNSResolversPage';
import { TLSProfilesPage } from './pages/TLSProfilesPage';
import { NativeServicesPage } from './pages/NativeServicesPage';
import { LogsPage } from './pages/LogsPage';
import { SessionsPage } from './pages/SessionsPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { RealFingerprintsPage } from './pages/RealFingerprintsPage';
import { CookieRobotPage } from './pages/CookieRobotPage';
import { SynchronizerPage } from './pages/SynchronizerPage';

function App() {
  return (
    <ErrorBoundary>
      <div className="min-h-screen bg-background text-foreground">
        <Routes>
          <Route element={<MainLayout />}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/profiles" element={<ProfilesPage />} />
            <Route path="/profiles/:id" element={<ProfileDetailPage />} />
            <Route path="/proxies" element={<ProxiesPage />} />
            <Route path="/cookies" element={<CookiesPage />} />
            <Route path="/tags" element={<TagsPage />} />
            <Route path="/anti-detection" element={<AntiDetectionPage />} />
            <Route path="/advanced-features" element={<AdvancedFeaturesPage />} />
            <Route path="/extensions" element={<ExtensionsPage />} />
            <Route path="/dns" element={<DNSResolversPage />} />
            <Route path="/tls" element={<TLSProfilesPage />} />
            <Route path="/native" element={<NativeServicesPage />} />
            <Route path="/logs" element={<LogsPage />} />
            <Route path="/sessions" element={<SessionsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/sync" element={<SyncPage />} />
            <Route path="/real-fingerprints" element={<RealFingerprintsPage />} />
            <Route path="/cookie-robot" element={<CookieRobotPage />} />
            <Route path="/synchronizer" element={<SynchronizerPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </div>
    </ErrorBoundary>
  );
}

export default App;
