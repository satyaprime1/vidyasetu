import React, { useState, useEffect } from 'react';
import {
  X,
  LogIn,
  UserPlus,
  AlertCircle,
  CheckCircle2,
  LogOut,
  Lock,
  Users,
  KeyRound,
  Trash2,
  ArrowLeft,
} from 'lucide-react';
import {
  loginWithCredentials,
  enrollNewStudent,
  unlockProfileWithPin,
} from '../../services/authSession';
import {
  listDeviceProfiles,
  getDeviceProfile,
  registerDeviceProfile,
  isValidFourDigitPin,
} from '../../services/deviceProfiles';

export default function AuthModal({
  isOpen,
  onClose,
  authenticatedStudent,
  activeStudent = null,
  isLocked = false,
  lockedStudent = null,
  onLoginSuccess,
  onLockSession,
  onSwitchStudent,
  onRemoveProfile,
  onLogout,
  language = 'en',
  requiredGate = false,
}) {
  const [profiles, setProfiles] = useState([]);
  const [mode, setMode] = useState('login'); // 'profiles' | 'pin_unlock' | 'pin_setup' | 'login' | 'enroll'
  const [selectedProfile, setSelectedProfile] = useState(null);
  const [pendingOnlineStudent, setPendingOnlineStudent] = useState(null);
  const [pinInput, setPinInput] = useState('');
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [enrollmentToken, setEnrollmentToken] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  useEffect(() => {
    if (!isOpen) return;
    const saved = listDeviceProfiles();
    setProfiles(saved);
    setError('');
    setSuccessMsg('');
    setPinInput('');
    setPassword('');

    if (isLocked && lockedStudent) {
      const prof = getDeviceProfile(lockedStudent.id) || lockedStudent;
      setSelectedProfile(prof);
      setMode(prof.hasPin ? 'pin_unlock' : 'login');
      if (!prof.hasPin && prof.username) setUsername(prof.username);
      return;
    }

    if (!authenticatedStudent && !activeStudent) {
      setMode(saved.length > 0 ? 'profiles' : 'login');
    }
  }, [isOpen, isLocked, lockedStudent, authenticatedStudent, activeStudent]);

  if (!isOpen) return null;

  const currentSessionStudent = authenticatedStudent || activeStudent;

  const refreshProfiles = () => {
    setProfiles(listDeviceProfiles());
  };

  const handleSelectProfile = (prof) => {
    setError('');
    setSuccessMsg('');
    setPinInput('');
    setSelectedProfile(prof);
    if (prof.hasPin) {
      setMode('pin_unlock');
    } else {
      setUsername(prof.username || '');
      setMode('login');
    }
  };

  const handlePinUnlock = async (e) => {
    e.preventDefault();
    if (!selectedProfile) return;
    setError('');
    setLoading(true);
    try {
      const res = await unlockProfileWithPin(selectedProfile.id, pinInput);
      if (!res.ok) {
        setError(res.error || 'Incorrect PIN.');
        refreshProfiles();
        return;
      }
      setPinInput('');
      onLoginSuccess?.(res.student, {
        offlineUnlocked: res.offlineUnlocked,
        restorePage: res.lastSafePage,
      });
      onClose?.();
    } finally {
      setLoading(false);
    }
  };

  const handlePinSetupSubmit = async (e) => {
    e.preventDefault();
    if (!pendingOnlineStudent) return;
    setError('');
    if (!isValidFourDigitPin(pinInput)) {
      setError('Please enter a 4-digit numeric PIN.');
      return;
    }
    setLoading(true);
    try {
      const res = await registerDeviceProfile(pendingOnlineStudent, pinInput);
      if (!res.ok) {
        setError(res.error || 'Could not save PIN.');
        return;
      }
      setPinInput('');
      const st = pendingOnlineStudent;
      setPendingOnlineStudent(null);
      refreshProfiles();
      onLoginSuccess?.(st);
      onClose?.();
    } finally {
      setLoading(false);
    }
  };

  const handleSkipPinSetup = () => {
    if (!pendingOnlineStudent) return;
    const st = pendingOnlineStudent;
    setPendingOnlineStudent(null);
    setPinInput('');
    onLoginSuccess?.(st);
    onClose?.();
  };

  const handleRemoveDeviceProfile = (studentId, e) => {
    e?.stopPropagation?.();
    onRemoveProfile?.(studentId);
    const updated = listDeviceProfiles();
    setProfiles(updated);
    if (updated.length === 0) {
      setMode('login');
    }
  };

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
        const devProfile = getDeviceProfile(res.student.id);
        if (!devProfile?.hasPin) {
          // Prompt student to set a 4-digit PIN for offline shared-device unlocking
          setPendingOnlineStudent(res.student);
          setPinInput('');
          setMode('pin_setup');
          return;
        }
        onLoginSuccess?.(res.student);
        onClose?.();
      } else if (mode === 'enroll') {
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

  const modalTitle = currentSessionStudent
    ? language === 'te'
      ? 'విద్యార్థి ఖాతా'
      : 'Student Session'
    : mode === 'profiles'
    ? language === 'te'
      ? 'విద్యార్థిని ఎంచుకోండి'
      : 'Who is studying?'
    : mode === 'pin_unlock'
    ? 'Unlock with 4-Digit PIN'
    : mode === 'pin_setup'
    ? 'Set Offline 4-Digit PIN'
    : mode === 'login'
    ? language === 'te'
      ? 'విద్యార్థి లాగిన్'
      : 'Student Sign In'
    : language === 'te'
    ? 'కొత్త నమోదు'
    : 'Student Enrollment';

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
            {modalTitle}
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

        {currentSessionStudent && !isLocked ? (
          <div className="mt-5 space-y-3">
            <div className="rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-4">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <p className="text-sm font-bold text-[#172033]">
                    {currentSessionStudent.name}
                  </p>
                  <p className="mt-0.5 text-xs text-slate-500">
                    @{currentSessionStudent.username} • {currentSessionStudent.grade}
                  </p>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                    authenticatedStudent
                      ? 'bg-emerald-50 text-emerald-700'
                      : 'bg-amber-50 text-amber-700'
                  }`}
                >
                  {authenticatedStudent ? 'Online Verified' : 'Offline PIN'}
                </span>
              </div>
            </div>

            {onLockSession && (
              <button
                type="button"
                onClick={() => {
                  onClose?.();
                  onLockSession();
                }}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-[#EDE9FE] bg-white py-2.5 text-xs font-bold text-[#4338CA] hover:bg-[#F8F7FF]"
              >
                <Lock className="h-4 w-4" />
                <span>Lock Screen (Keep Progress)</span>
              </button>
            )}

            {onSwitchStudent && (
              <button
                type="button"
                onClick={() => {
                  onClose?.();
                  onSwitchStudent();
                }}
                className="flex w-full items-center justify-center gap-2 rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] py-2.5 text-xs font-bold text-[#172033] hover:bg-[#EDE9FE]"
              >
                <Users className="h-4 w-4" />
                <span>Switch Student</span>
              </button>
            )}

            <button
              type="button"
              onClick={() => {
                onLogout?.();
                onClose?.();
              }}
              className="flex w-full items-center justify-center gap-2 rounded-xl border border-rose-200 bg-rose-50 py-2.5 text-xs font-bold text-rose-700 hover:bg-rose-100"
            >
              <LogOut className="h-4 w-4" />
              <span>Sign Out</span>
            </button>

            {onRemoveProfile && (
              <button
                type="button"
                onClick={() => {
                  onRemoveProfile(currentSessionStudent.id);
                  onClose?.();
                }}
                className="flex w-full items-center justify-center gap-2 rounded-xl py-2 text-[11px] font-semibold text-slate-500 hover:text-rose-600"
              >
                <Trash2 className="h-3.5 w-3.5" />
                <span>Remove Profile from Device (Keeps Pending Sync)</span>
              </button>
            )}
          </div>
        ) : mode === 'profiles' ? (
          <div className="mt-4 space-y-3">
            <p className="text-xs text-slate-500">
              Select your profile to unlock with your 4-digit PIN, or sign in with a new account.
            </p>
            <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
              {profiles.map((prof) => (
                <div
                  key={prof.id}
                  onClick={() => handleSelectProfile(prof)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter' || e.key === ' ') handleSelectProfile(prof);
                  }}
                  className="flex cursor-pointer items-center justify-between rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-3 transition-colors hover:border-[#4338CA] hover:bg-white"
                >
                  <div className="flex items-center gap-3">
                    <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#4338CA] to-[#8B5CF6] text-xs font-bold text-white">
                      {prof.avatarInitials}
                    </div>
                    <div>
                      <p className="text-sm font-bold text-[#172033]">{prof.name}</p>
                      <p className="text-[11px] text-slate-500">
                        @{prof.username} • {prof.hasPin ? '4-digit PIN ready' : 'Online sign-in'}
                      </p>
                    </div>
                  </div>
                  <button
                    type="button"
                    aria-label={`Remove ${prof.name}`}
                    onClick={(e) => handleRemoveDeviceProfile(prof.id, e)}
                    className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                    title="Remove from device (preserves unsynced data)"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>

            <button
              type="button"
              onClick={() => {
                setError('');
                setMode('login');
              }}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#4338CA] py-2.5 text-xs font-bold text-white hover:bg-[#3730A3]"
            >
              <LogIn className="h-4 w-4" />
              <span>Sign In / Add Student</span>
            </button>
          </div>
        ) : mode === 'pin_unlock' && selectedProfile ? (
          <form onSubmit={handlePinUnlock} className="mt-4 space-y-4">
            <div className="flex items-center gap-3 rounded-2xl border border-[#EDE9FE] bg-[#F8F7FF] p-3.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-[#4338CA] to-[#8B5CF6] text-xs font-bold text-white">
                {selectedProfile.avatarInitials}
              </div>
              <div>
                <p className="text-sm font-bold text-[#172033]">{selectedProfile.name}</p>
                <p className="text-xs text-slate-500">
                  @{selectedProfile.username} • Enter 4-digit PIN
                </p>
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500">
                4-Digit PIN
              </label>
              <input
                type="password"
                inputMode="numeric"
                pattern="\d{4}"
                maxLength={4}
                required
                autoFocus
                value={pinInput}
                onChange={(e) => setPinInput(e.target.value.replace(/\D/g, '').slice(0, 4))}
                placeholder="••••"
                className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-center text-lg font-bold tracking-[0.5em] text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
              />
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || pinInput.length !== 4}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#4338CA] py-2.5 text-sm font-semibold text-white hover:bg-[#3730A3] disabled:opacity-50"
            >
              <KeyRound className="h-4 w-4" />
              <span>{loading ? 'Unlocking...' : 'Unlock Profile'}</span>
            </button>

            <div className="flex items-center justify-between text-xs">
              <button
                type="button"
                onClick={() => {
                  setError('');
                  setPinInput('');
                  if (onSwitchStudent && isLocked) {
                    onSwitchStudent();
                  } else {
                    setMode('profiles');
                  }
                }}
                className="inline-flex items-center gap-1 font-semibold text-slate-500 hover:text-[#4338CA]"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Switch Student</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  setError('');
                  setUsername(selectedProfile.username || '');
                  setMode('login');
                }}
                className="font-semibold text-[#4338CA] hover:underline"
              >
                Use Password Instead
              </button>
            </div>
          </form>
        ) : mode === 'pin_setup' && pendingOnlineStudent ? (
          <form onSubmit={handlePinSetupSubmit} className="mt-4 space-y-4">
            <p className="text-xs leading-relaxed text-slate-600">
              Welcome, <strong>{pendingOnlineStudent.name}</strong>! Set a 4-digit PIN so you can unlock your profile quickly even when offline on this shared device.
            </p>
            <div>
              <label className="block text-xs font-semibold text-slate-500">
                Choose a 4-Digit PIN
              </label>
              <input
                type="password"
                inputMode="numeric"
                pattern="\d{4}"
                maxLength={4}
                required
                autoFocus
                value={pinInput}
                onChange={(e) => setPinInput(e.target.value.replace(/\D/g, '').slice(0, 4))}
                placeholder="••••"
                className="mt-1 w-full rounded-xl border border-[#EDE9FE] bg-[#F8F7FF] px-3.5 py-2.5 text-center text-lg font-bold tracking-[0.5em] text-[#172033] focus:border-[#4338CA] focus:bg-white focus:outline-none"
              />
            </div>

            {error && (
              <div className="flex items-start gap-2 rounded-xl bg-rose-50 p-3 text-xs text-rose-700">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            <button
              type="submit"
              disabled={loading || pinInput.length !== 4}
              className="w-full rounded-xl bg-[#4338CA] py-2.5 text-sm font-semibold text-white hover:bg-[#3730A3] disabled:opacity-50"
            >
              {loading ? 'Saving PIN...' : 'Save 4-Digit PIN & Continue'}
            </button>

            <button
              type="button"
              onClick={handleSkipPinSetup}
              className="w-full text-center text-xs font-semibold text-slate-500 hover:text-[#172033]"
            >
              Skip for now
            </button>
          </form>
        ) : (
          <>
            {profiles.length > 0 && (
              <button
                type="button"
                onClick={() => {
                  setError('');
                  setMode('profiles');
                }}
                className="mt-3 inline-flex items-center gap-1.5 text-xs font-semibold text-[#4338CA] hover:underline"
              >
                <ArrowLeft className="h-3.5 w-3.5" />
                <span>Back to Saved Profiles ({profiles.length})</span>
              </button>
            )}

            <div className="mt-3 flex gap-2 rounded-xl bg-[#F8F7FF] p-1">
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
