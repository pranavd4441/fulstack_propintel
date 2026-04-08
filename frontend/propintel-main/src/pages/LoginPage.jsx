/**
 * LoginPage.jsx
 * JWT login form. Redirects to dashboard on success.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { ButtonSpinner } from '../components/Loader';

export default function LoginPage() {
  const { login, authError, loading } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  const handleSubmit = async (e) => {
    e.preventDefault();
    const ok = await login(username, password);
    if (ok) navigate('/dashboard');
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-gray-50 px-4">
      <div className="w-full max-w-sm">
        <div className="rounded-2xl border border-gray-200 bg-white shadow-lg p-8 space-y-6">

          {/* Logo */}
          <div className="text-center space-y-1">
            <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-purple-600 text-white text-xl font-bold mx-auto">
              P
            </div>
            <h1 className="text-xl font-bold text-gray-800">PropIntel</h1>
            <p className="text-sm text-gray-400">Sign in to your account</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            <div className="space-y-1">
              <label className="text-xs font-medium text-gray-600">Username</label>
              <input
                type="text"
                value={username}
                onChange={e => setUsername(e.target.value)}
                required
                autoFocus
                className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm
                           focus:border-purple-400 focus:outline-none focus:ring-2 focus:ring-purple-100"
                placeholder="your username"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-gray-600">Password</label>
              <input
                type="password"
                value={password}
                onChange={e => setPassword(e.target.value)}
                required
                className="w-full rounded-lg border border-gray-200 px-3 py-2 text-sm
                           focus:border-purple-400 focus:outline-none focus:ring-2 focus:ring-purple-100"
                placeholder="••••••••"
              />
            </div>

            {authError && (
              <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-sm text-red-600">
                {authError}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full rounded-xl bg-purple-600 py-2.5 text-sm font-semibold text-white
                         hover:bg-purple-700 disabled:opacity-50 flex items-center justify-center"
            >
              {loading && <ButtonSpinner />}
              {loading ? 'Signing in…' : 'Sign in'}
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
