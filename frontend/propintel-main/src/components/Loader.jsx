/**
 * Loader.jsx
 * Reusable loading indicator with optional message.
 */
export default function Loader({ message = 'Loading…', size = 'md', overlay = false }) {
  const sizes = {
    sm: 'h-4 w-4 border-2',
    md: 'h-8 w-8 border-2',
    lg: 'h-12 w-12 border-4',
  };

  const spinner = (
    <div className="flex flex-col items-center gap-3">
      <div
        className={`${sizes[size]} rounded-full border-gray-200 border-t-purple-600 animate-spin`}
      />
      {message && (
        <p className="text-sm text-gray-500 text-center max-w-xs">{message}</p>
      )}
    </div>
  );

  if (overlay) {
    return (
      <div className="absolute inset-0 flex items-center justify-center bg-white/80 backdrop-blur-sm rounded-xl z-10">
        {spinner}
      </div>
    );
  }

  return (
    <div className="flex items-center justify-center py-8">
      {spinner}
    </div>
  );
}

/** Inline loader for buttons */
export function ButtonSpinner() {
  return (
    <span className="inline-block h-4 w-4 rounded-full border-2 border-white/30 border-t-white animate-spin mr-2" />
  );
}
