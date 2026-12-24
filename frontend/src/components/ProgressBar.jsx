export default function ProgressBar({ value = 0, label, showPercent = true }) {
  const clamped = Math.max(0, Math.min(100, Number(value) || 0));
  return (
    <div className="progress-bar-wrap">
      {(label || showPercent) && (
        <div className="progress-bar-header">
          {label && <span className="progress-bar-label">{label}</span>}
          {showPercent && (
            <span className="progress-bar-pct">{clamped.toFixed(2)}%</span>
          )}
        </div>
      )}
      <div
        className="progress-track"
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div
          className={`progress-fill ${clamped >= 100 ? "complete" : ""}`}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}
