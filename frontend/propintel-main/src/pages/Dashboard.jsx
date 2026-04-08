/**
 * Dashboard.jsx
 * The main application page. Shows the property lookup panel.
 */
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import DemoForm from '../components/DemoForm';

export default function Dashboard() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Top nav */}
      <nav className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-purple-600 text-white text-xs font-bold flex items-center justify-center">
            P
          </div>
          <span className="font-semibold text-gray-800 text-sm">PropIntel</span>
          <span className="ml-2 text-xs px-2 py-0.5 rounded-full bg-purple-50 text-purple-600 border border-purple-100">
            Dashboard
          </span>
        </div>
        <div className="flex items-center gap-3">
          {user && (
            <span className="text-xs text-gray-400">
              {user.username}
            </span>
          )}
          <button
            onClick={handleLogout}
            className="text-xs text-gray-400 hover:text-gray-700 transition-colors"
          >
            Sign out
          </button>
        </div>
      </nav>

      {/* Main content */}
      <main className="max-w-3xl mx-auto px-4 py-8">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-gray-800">Property Intelligence</h1>
          <p className="text-sm text-gray-400 mt-1">
            Lookup 7/12 extracts, IGR transaction history, and risk assessments for any Maharashtra property.
          </p>
        </div>
        <DemoForm />
      </main>
    </div>
  );
}
