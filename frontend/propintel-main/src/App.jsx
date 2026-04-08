import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import LoginPage from './pages/LoginPage';
import Dashboard from './pages/Dashboard';

// ── Auth guard ────────────────────────────────────────────────────────────────

function RequireAuth({ children }) {
  const { authed } = useAuth();
  if (!authed) return <Navigate to="/login" replace />;
  return children;
}

// ── Landing placeholder ───────────────────────────────────────────────────────

function LandingPlaceholder() {
  const navigate = useNavigate();

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-white gap-6 px-4">
      <div className="text-center space-y-2">
        <div className="w-16 h-16 rounded-2xl bg-purple-600 text-white text-2xl font-bold flex items-center justify-center mx-auto">
          P
        </div>
        <h1 className="text-3xl font-bold text-gray-800">PropIntel</h1>
        <p className="text-gray-400 max-w-sm">
          Maharashtra property intelligence platform.
          7/12 extracts, IGR history, and AI-powered risk assessment.
        </p>
      </div>

      <div className="flex gap-3">
        <button
          onClick={() => navigate('/login')}
          className="rounded-xl bg-purple-600 px-6 py-2.5 text-sm font-semibold text-white hover:bg-purple-700 transition-colors"
        >
          Sign in
        </button>

        <button
          onClick={() => navigate('/dashboard')}
          className="rounded-xl border border-gray-200 px-6 py-2.5 text-sm font-medium text-gray-600 hover:bg-gray-50 transition-colors"
        >
          Try demo
        </button>
      </div>

      <p className="text-xs text-gray-300">
        Replace this placeholder with your existing landing components in App.jsx
      </p>
    </div>
  );
}

// ── App ───────────────────────────────────────────────────────────────────────

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/" element={<LandingPlaceholder />} />
          <Route path="/login" element={<LoginPage />} />
          <Route
            path="/dashboard"
            element={
              <RequireAuth>
                <Dashboard />
              </RequireAuth>
            }
          />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}