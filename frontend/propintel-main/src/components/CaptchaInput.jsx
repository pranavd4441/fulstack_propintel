/**
 * CaptchaInput.jsx
 *
 * Renders the Bhulekh CAPTCHA image and an input for the user's answer.
 * Used in the two-phase property lookup flow.
 *
 * Props
 * ─────
 *   imageB64     — base64 PNG string from the backend
 *   onSubmit     — (answer: string) => void
 *   loading      — boolean — disable during submission
 *   isRetry      — boolean — show "wrong answer" warning if true
 *   attemptsLeft — number
 */
import { useState } from 'react';
import { ButtonSpinner } from './Loader';

export default function CaptchaInput({ imageB64, onSubmit, loading, isRetry, attemptsLeft }) {
  const [answer, setAnswer] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!answer.trim()) return;
    onSubmit(answer.trim());
    setAnswer('');
  };

  return (
    <div className="rounded-xl border border-amber-200 bg-amber-50 p-5 space-y-4">
      {/* Header */}
      <div className="flex items-start gap-3">
        <div className="flex-shrink-0 w-8 h-8 rounded-full bg-amber-100 flex items-center justify-center text-amber-700 text-sm font-bold">
          !
        </div>
        <div>
          <p className="text-sm font-semibold text-amber-800">CAPTCHA required</p>
          <p className="text-xs text-amber-600 mt-0.5">
            The Bhulekh portal requires manual CAPTCHA verification.
            Read the image below and type what you see.
          </p>
        </div>
      </div>

      {/* Wrong answer warning */}
      {isRetry && (
        <div className="rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700">
          Incorrect CAPTCHA. Please try again with the new image.
          {attemptsLeft !== undefined && (
            <span className="font-semibold ml-1">({attemptsLeft} attempt{attemptsLeft !== 1 ? 's' : ''} remaining)</span>
          )}
        </div>
      )}

      {/* CAPTCHA image */}
      {imageB64 && (
        <div className="flex justify-center">
          <div className="rounded-lg border-2 border-amber-300 bg-white p-2 shadow-sm">
            <img
              src={`data:image/png;base64,${imageB64}`}
              alt="CAPTCHA"
              className="h-16 object-contain select-none"
              draggable={false}
            />
          </div>
        </div>
      )}

      {/* Input + submit */}
      <form onSubmit={handleSubmit} className="flex gap-2">
        <input
          type="text"
          value={answer}
          onChange={e => setAnswer(e.target.value.toUpperCase())}
          placeholder="Type CAPTCHA here…"
          disabled={loading}
          maxLength={10}
          autoComplete="off"
          autoCapitalize="characters"
          className="flex-1 rounded-lg border border-amber-300 bg-white px-3 py-2 text-sm
                     font-mono tracking-widest text-gray-800 placeholder-gray-400
                     focus:border-amber-500 focus:outline-none focus:ring-2 focus:ring-amber-100
                     disabled:bg-gray-50 disabled:text-gray-400"
        />
        <button
          type="submit"
          disabled={loading || !answer.trim()}
          className="rounded-lg bg-amber-500 px-4 py-2 text-sm font-semibold text-white
                     hover:bg-amber-600 disabled:opacity-50 disabled:cursor-not-allowed
                     flex items-center transition-colors"
        >
          {loading && <ButtonSpinner />}
          Verify
        </button>
      </form>

      {/* Hint */}
      <p className="text-xs text-amber-500">
        The dropdowns and survey number have already been filled automatically.
        Only the CAPTCHA needs your input.
      </p>
    </div>
  );
}
