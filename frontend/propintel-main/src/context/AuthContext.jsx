/**
 * AuthContext.jsx
 * Global authentication state via React Context.
 * Wraps the app so any component can read auth state or call login/logout.
 */
import { createContext, useContext, useState, useCallback } from 'react';
import { login as apiLogin, logout as apiLogout, isAuthenticated } from '../services/apiService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser]       = useState(null);
  const [authed, setAuthed]   = useState(isAuthenticated);
  const [authError, setAuthError] = useState(null);
  const [loading, setLoading] = useState(false);

  const login = useCallback(async (username, password) => {
    setLoading(true);
    setAuthError(null);
    try {
      await apiLogin(username, password);
      setUser({ username });
      setAuthed(true);
      return true;
    } catch (err) {
      setAuthError(err.message);
      return false;
    } finally {
      setLoading(false);
    }
  }, []);

  const logout = useCallback(() => {
    apiLogout();
    setUser(null);
    setAuthed(false);
  }, []);

  return (
    <AuthContext.Provider value={{ user, authed, authError, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
