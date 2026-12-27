import React, { useState } from 'react';
import { X, LogIn, UserPlus, AlertCircle, CheckCircle2, LogOut } from 'lucide-react';
import { loginWithCredentials, enrollNewStudent } from '../../services/authSession';

export default function AuthModal({
  isOpen,
  onClose,
  authenticatedStudent,
  onLoginSuccess,
  onLogout,
  language = 'en',
  requiredGate = false,
}) {
  const [mode, setMode] = useState('login'); // 'login' | 'enroll'
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [enrollmentToken, setEnrollmentToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  if (!isOpen) return null;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');
    setLoading(true);

    try {
      if (mode === 'login') {
        const res = await loginWithCredentials({ username, password });
        if (!res.ok) {
          setError(res.error);
          return;
        }
        setPassword('');
        onLoginSuccess?.(res.student);
        onClose?.();
      } else {
        const res = await enrollNewStudent({
          enrollment_token: enrollmentToken,
          username,
          password,
        });
        if (!res.ok) {
          setError(res.error);
          return;
        }
        setPassword('');
        setEnrollmentToken('');
        setSuccessMsg('Enrollment successful! You can now sign in.');
        setMode('login');
      }
    } finally {
      setLoading(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#172033]/50 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="auth-modal-title"
    >
      <div className="vs-glass-popover w-full max-w-md rounded-3xl border border-[#EDE9FE] p-6">
        <div className="flex items-center justify-between border-b border-slate-100 pb-4">
          <h2 id="auth-modal-title" className="text-lg font-extrabold text-[#172033]">
            {authenticatedStudent
              ? language === 'te'
                ? 'విద్యార్థి ఖాతా'
                : 'Student Session'
              : mode === 'login'
              ? language === 'te'
                ? 'విద్యార్థి లాగిన్'
                : 'Student Sign In'
              : language === 'te'
              ? 'కొత్త నమోదు'
              : 'Student Enrollment'}
          </h2>
          {!requiredGate && onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close modal"
              className="rounded-lg p-1.5 text-slate-400 hover:bg-[#F8F7FF] hover:text-[#172033]"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>

        {authenticatedStudent ? (
          <div className="mt-5 space-y-4">
            <div className="rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4">
              <p className="text-sm font-bold text-[#172033]">
                {authenticatedStudent.name}
              </p>
              <p className="mt-0.5 text-xs text-slate-500">
                @{authenticatedStudent.username} • {authenticatedStudent.grade}
              </p>
            </div>

            <button
              type="button"
              onClick={() => {
                onLogout?.();
                onClose();
              }}
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 py-2.5 text-xs font-bold text-rose-700 hover:bg-rose-100"
            >
              <LogOut className="h-4 w-4" />
              <span>Sign Out</span>
            </button>
          </div>
        ) : (
          <>
            <div className="mt-4 flex gap-2 rounded-xl bg-[#F8F7FF] p-1">
              <button
                type="button"
                onClick={() => {
                  setMode('login');
                  setError('');
                }}
                className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-bold ${
                  mode === 'login'
                    ? 'bg-[#4338CA] text-white'
                    : 'text-slate-600'
                }`}
              >
                <LogIn className="h-3.5 w-3.5" />
                <span>Sign In</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setMode('enroll');
                  setError('');
                }}
                className={`flex flex-1 items-center justify-center gap-1.5 rounded-lg py-2 text-xs font-bold ${
                  mode === 'enroll'
                    ? 'bg-[#4338CA] text-white'
                    : 'text-slate-600'
                }`}
              >
                <UserPlus className="h-3.5 w-3.5" />
                <span>Enroll</span>
              </button>
            </div>

            <form onSubmit={handleSubmit} className="mt-4 space-y-3.5">
              {mode === 'enroll' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-500">
                    Enrollment Token
                  </label>
                  <input
                    type="text"
                    required
                    value={enrollmentToken}
                    onChange={(e) => setEnrollmentToken(e.target.value)}
                    placeholder="Enter one-time token"
                    className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-sm text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
                  />
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-500">
                  Username
                </label>
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. ananya"
                  className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-sm text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-500">
                  Password
                </label>
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-sm text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
                />
              </div>

              {error && (
                <div className="flex items-start gap-2 rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </div>
              )}

              {successMsg && (
                <div className="flex items-start gap-2 rounded-xl bg-emerald-50 p-3 text-xs text-[#16A34A]">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{successMsg}</span>
                </div>
              )}

              <button
                type="submit"
                disabled={loading}
                className="w-full rounded-xl bg-[#4338CA] py-2.5 text-sm font-semibold text-white hover:bg-[#3730A3] disabled:opacity-50"
              >
                {loading
                  ? 'Please wait...'
                  : mode === 'login'
                  ? 'Sign In'
                  : 'Complete Enrollment'}
              </button>
            </form>
          </>
        )}
      </div>
    </div>
  );
}
