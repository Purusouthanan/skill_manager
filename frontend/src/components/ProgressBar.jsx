export default function ProgressBar({ value = 0, label, variant = "primary" }) {
  const numeric = Number.isFinite(Number(value)) ? Number(value) : 0;
  const clamped = Math.max(0, Math.min(100, numeric));
  const fillClass =
    clamped >= 100
      ? "progress-fill-success"
      : variant === "warning"
        ? "progress-fill-warning"
        : "progress-fill-primary";

  return (
    <div className="progress-wrapper">
      {label !== undefined && (
        <div className="progress-header">
          <span>{label}</span>
          <span>{clamped.toFixed(2).replace(/\.00$/, "")}%</span>
        </div>
      )}
      <div
        className="progress-track"
        role="progressbar"
        aria-valuenow={clamped}
        aria-valuemin={0}
        aria-valuemax={100}
      >
        <div className={`progress-fill ${fillClass}`} style={{ width: `${clamped}%` }} />
      </div>
    </div>
  );
}
